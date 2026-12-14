import os
import re
import sys

import loris_core.exitcode
from loris_core.logging import log_error_exit
from loris_utils.fs import remove_empty_directories
from sqlalchemy import inspect

from loris_dicom_to_bids_converter.base_pipeline import BasePipeline


class PushImagingFilesToS3Pipeline(BasePipeline):
    """
    Pipeline that extends the BasePipeline class and pushes the data onto an S3 bucket, change the
    path locations to the S3 URLs and remove the files on the filesystem once done.

    Functions that starts with _ are functions specific to the PushToS3Pipeline class.
    """

    def __init__(self, loris_getopt_obj, script_name):
        """
        Initiate the PushImagingFilesToS3Pipeline class and runs the different steps required to
        push the data to S3 and update the file paths in the database.

        :param loris_getopt_obj: the LorisGetOpt object with getopt values provided to the pipeline
         :type loris_getopt_obj: LorisGetOpt obj
        :param script_name: name of the script calling this class
         :type script_name: str
        """

        super().__init__(loris_getopt_obj, script_name)
        self.init_session_info()

        # ------------------------------------------------------------------------------------------
        # Set 'Inserting' flag to 1 in mri_upload
        # ------------------------------------------------------------------------------------------
        self.mri_upload.inserting = True
        self.env.db.commit()

        # ------------------------------------------------------------------------------------------
        # Get S3 object from loris_getopt object
        # ------------------------------------------------------------------------------------------
        self.s3_obj = self.loris_getopt_obj.s3_obj
        if not self.s3_obj.s3:
            log_error_exit(self.env, "S3 configs not configured properly", loris_core.exitcode.S3_SETTINGS_FAILURE)

        # ------------------------------------------------------------------------------------------
        # Get all the files from files, parameter_file and violation tables
        # ------------------------------------------------------------------------------------------
        self.files_to_push_list = []
        self._get_files_to_push_list()

        # ------------------------------------------------------------------------------------------
        # Upload files to S3
        # ------------------------------------------------------------------------------------------
        self._upload_files_to_s3()

        # ------------------------------------------------------------------------------------------
        # Update table file paths and delete file from file system
        # ------------------------------------------------------------------------------------------
        for file_info in self.files_to_push_list:
            rel_path = file_info["original_file_path_field_value"]
            full_path = os.path.join(self.data_dir, rel_path)
            if self.s3_obj.check_if_file_key_exists_in_bucket(rel_path):
                self._update_database_tables_with_s3_path(file_info)
                print(f"Deletion of {rel_path} on the local file system")
                if os.path.isfile(full_path):
                    # if mri_violations is warning, the file might already have been deleted
                    os.remove(full_path)

        self._clean_up_empty_folders()
        self.mri_upload.inserting = False
        self.env.db.commit()
        sys.exit(loris_core.exitcode.SUCCESS)

    def _get_files_to_push_list(self):
        """
        Get the list of files that need to be pushed to S3 from the database tables.
        """

        # Get files in the files table
        self._get_list_of_files_from_files()

        # Get files in the parameter_file table
        self._get_list_of_files_from_parameter_file()

        # Get list of files in mri_protocol_violated_scans table
        self._get_list_of_files_from_mri_protocol_violated_scans()

        # Get list of files in mri_violations_log
        self._get_list_of_files_from_mri_violations_log()

    def _get_list_of_files_from_files(self):
        """
        Get the list of files associated to the TarchiveID present in the files table.
        """

        for file in self.dicom_archive.mri_files:
            # Get the raw path of that file, without converting it to a Python path object.
            raw_path: str = str(inspect(file).attrs.path.loaded_value)
            if raw_path.startswith('s3:/'):
                # skip since file already pushed to S3
                continue
            self.files_to_push_list.append({
                "table_name": "files",
                "id_field_name": "FileID",
                "id_field_value": file.id,
                "file_path_field_name": "File",
                "original_file_path_field_value": raw_path
            })

    def _get_list_of_files_from_parameter_file(self):
        """
        Get the list of files associated to the TarchiveID present in the parameter_file table.
        """

        file_ids = [v["id_field_value"] for v in self.files_to_push_list] if self.files_to_push_list else []

        files_info = []
        for file_id in file_ids:
            files_info.extend(self.imaging_obj.get_bids_files_info_from_parameter_file_for_file_id(file_id))
            pic_entry_dict = self.imaging_obj.grep_parameter_value_from_file_id_and_parameter_name(
                file_id, "check_pic_filename"
            )
            if pic_entry_dict:
                # for the pic, we need to add the pic/ subdir to the Value
                # otherwise, it will not be found on the filesystem
                pic_entry_dict["Value"] = "pic/" + pic_entry_dict["Value"]

            files_info.extend([pic_entry_dict])

        for file_entry in files_info:
            if not file_entry:
                continue
            self.files_to_push_list.append({
                "table_name": "parameter_file",
                "id_field_name": "ParameterFileID",
                "id_field_value": file_entry["ParameterFileID"],
                "file_path_field_name": "Value",
                "original_file_path_field_value": file_entry["Value"]
            })

    def _get_list_of_files_from_mri_protocol_violated_scans(self):
        """
        Get the list of files associated to the TarchiveID present in the
        mri_protocol_violated_scans table. Will also return the JSON, BVAL and BVEC files associated
        to protocol violated scan.
        """

        entries = self.imaging_obj.mri_prot_viol_scan_db_obj.get_protocol_violations_for_tarchive_id(
            self.dicom_archive.id
        )

        for entry in entries:
            if entry['minc_location'].startswith('s3://'):
                # skip since file already pushed to S3
                continue
            if not os.path.exists(os.path.join(self.data_dir, entry['minc_location'])):
                # violation has been rerun or moved
                continue
            self.files_to_push_list.append({
                "table_name": "mri_protocol_violated_scans",
                "id_field_name": "ID",
                "id_field_value": entry["ID"],
                "file_path_field_name": "minc_location",
                "original_file_path_field_value": entry["minc_location"]
            })
            self._get_violations_extra_bids_files(entry["minc_location"])

    def _get_list_of_files_from_mri_violations_log(self):
        """
        Get the list of files associated to the TarchiveID present in the mri_violations_log table.
        Will also return the JSON, BVAL and BVEC files associated to exclude violations. (Warning
        violations are also stored in the files table and BIDS related file already queried from
        parameter_file).
        """

        exclude_entries = self.imaging_obj.mri_viol_log_db_obj.get_violations_for_tarchive_id(
            self.dicom_archive.id, "exclude"
        )
        warning_entries = self.imaging_obj.mri_viol_log_db_obj.get_violations_for_tarchive_id(
            self.dicom_archive.id, "warning"
        )

        for entry in exclude_entries + warning_entries:
            if entry['MincFile'].startswith('s3://'):
                # skip since file already pushed to S3
                continue
            if not os.path.exists(os.path.join(self.data_dir, entry['MincFile'])):
                # violation has been rerun or moved
                continue
            self.files_to_push_list.append({
                "table_name": "mri_violations_log",
                "id_field_name": "LogID",
                "id_field_value": entry["LogID"],
                "file_path_field_name": "MincFile",
                "original_file_path_field_value": entry["MincFile"]
            })
            if entry["Severity"] == "exclude":
                self._get_violations_extra_bids_files(entry["MincFile"])

    def _get_violations_extra_bids_files(self, nifti_file_path):
        """
        Determine the extra BIDS file paths for violations that will need to be pushed to S3
        (those are not stored in the database).

        :param nifti_file_path: path to the NIfTI file
         :type nifti_file_path: str
        """

        extra_files_list = [
            re.sub(r"\.nii(\.gz)?$", '.json', nifti_file_path),
            re.sub(r"\.nii(\.gz)?$", '.bval', nifti_file_path),
            re.sub(r"\.nii(\.gz)?$", '.bvec', nifti_file_path)
        ]

        for extra_file_path in extra_files_list:
            if os.path.isfile(os.path.join(self.data_dir, extra_file_path)):
                self.files_to_push_list.append({
                    "table_name": None,
                    "original_file_path_field_value": extra_file_path
                })

    def _upload_files_to_s3(self):
        """
        Loop through the list of files to push to S3 and upload them to the S3 bucket.
        """

        for file in self.files_to_push_list:
            file_full_path = os.path.join(self.data_dir, file["original_file_path_field_value"])
            s3_path = file["original_file_path_field_value"]
            file["s3_link"] = "/".join(["s3:/", self.s3_obj.bucket_name, s3_path])

            self.s3_obj.upload_file(file_full_path, file["s3_link"])

    def _update_database_tables_with_s3_path(self, file_info):
        """
        Update the database tables with the new S3 path for the files that were pushed to the
        bucket.

        :param file_info: dictionary with the table row information for the file to update
         :type file_info: dict
        """

        table_name = file_info["table_name"]
        s3_link = file_info["s3_link"]
        entry_id = file_info["id_field_value"] if "id_field_value" in file_info.keys() else None
        field_to_update = file_info["file_path_field_name"] if "file_path_field_name" in file_info.keys() else None

        if not table_name:
            # for extra JSON, BVAL and BVEC files in violation tables that are not registered in DB
            # for now
            return
        elif table_name == "parameter_file":
            print(f"UPDATING TABLE {table_name} with link {s3_link}")
            self.imaging_obj.param_file_db_obj.update_parameter_file(s3_link, entry_id)
        elif table_name == "files":
            self.imaging_obj.files_db_obj.update_files(entry_id, (field_to_update,), (s3_link,))
        elif table_name == "mri_protocol_violated_scans":
            self.imaging_obj.mri_prot_viol_scan_db_obj.update_protocol_violated_scans(
                entry_id, (field_to_update,), (s3_link,)
            )
        elif table_name == "mri_violations_log":
            self.imaging_obj.mri_viol_log_db_obj.update_violations_log(entry_id, (field_to_update,), (s3_link,))

    def _clean_up_empty_folders(self):
        """
        Remove empty folders from the file system.
        """

        # remove empty folders from file system
        print("Cleaning up empty folders")
        assembly_dir = self.data_dir / 'assembly_bids' / f'sub-{self.session.candidate.cand_id}'
        pic_dir = self.data_dir / 'pic' / str(self.session.candidate.cand_id)
        trashbin_dir = self.data_dir / 'trashbin'
        if assembly_dir.exists():
            remove_empty_directories(assembly_dir)
        if pic_dir.exists():
            remove_empty_directories(pic_dir)
        if trashbin_dir.exists():
            remove_empty_directories(trashbin_dir)
