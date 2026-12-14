import getpass
from datetime import date, datetime
from pathlib import Path

from loris_core.db.models.bids_file import DbBidsFile
from loris_core.db.models.dicom_archive import DbDicomArchive
from loris_core.db.models.file import DbFile
from loris_core.db.models.imaging_file_type import DbImagingFileType
from loris_core.db.models.mri_scan_type import DbMriScanType
from loris_core.db.models.mri_scanner import DbMriScanner
from loris_core.db.models.session import DbSession
from loris_core.env import Env


def register_mri_file(
    env: Env,
    file_path: Path,
    file_type: DbImagingFileType,
    session: DbSession,
    bids_info: DbBidsFile | None,
    scan_type: DbMriScanType | None,
    scanner: DbMriScanner | None,
    dicom_archive: DbDicomArchive | None,
    series_instance_uid: str | None,
    echo_time: float | None,
    echo_number: str | None,
    phase_encoding_direction: str | None,
    acquisition_date: date | None,
    caveat: bool,
) -> DbFile:
    """
    Register an MRI file in the database.
    """

    file = DbFile(
        path                     = file_path,
        file_type                = file_type.name,
        session_id               = session.id,
        inserted_by_user_id      = getpass.getuser(),
        insert_time              = datetime.now(),
        coordinate_space         = 'native',
        output_type              = 'native',
        series_uid               = series_instance_uid,
        echo_time                = echo_time,
        echo_number              = echo_number,
        phase_encoding_direction = phase_encoding_direction,
        source_file_id           = None,
        bids_info_id             = bids_info.id if bids_info is not None else None,
        scan_type_id             = scan_type.id if scan_type is not None else None,
        scanner_id               = scanner.id if scanner is not None else None,
        dicom_archive_id         = dicom_archive.id if dicom_archive is not None else None,
        caveat                   = caveat,
        acquisition_date         = acquisition_date,
    )

    env.db.add(file)
    env.db.flush()

    return file
