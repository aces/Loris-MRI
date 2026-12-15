from datetime import date, datetime
from pathlib import Path

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.dicom_archive_file as db_dicom_archive_file
import loris_core.db.models.dicom_archive_series as db_dicom_archive_series
import loris_core.db.models.file as db_file
import loris_core.db.models.mri_scan_protocol_identification_error as db_mri_scan_protocol_identification_error
import loris_core.db.models.mri_scan_protocol_validation_error as db_mri_scan_protocol_validation_error
import loris_core.db.models.mri_upload as db_mri_upload
import loris_core.db.models.session as db_session
from loris_core.db.base import Base
from loris_core.db.decorators.string_path import StringPath


class DbDicomArchive(Base):
    __tablename__ = 'tarchive'

    id                       : Mapped[int]             = mapped_column('TarchiveID', primary_key=True)
    study_instance_uid       : Mapped[str]             = mapped_column('StudyInstanceUID')
    patient_id               : Mapped[str]             = mapped_column('PatientID', default='')
    patient_name             : Mapped[str]             = mapped_column('PatientName', default='')
    patient_birthdate        : Mapped[date | None]     = mapped_column('PatientDoB')
    patient_sex              : Mapped[str | None]      = mapped_column('PatientSex')
    institution_name         : Mapped[str | None]      = mapped_column('InstitutionName')
    last_update              : Mapped[datetime | None] = mapped_column('LastUpdate')
    date_acquired            : Mapped[date | None]     = mapped_column('DateAcquired')
    date_first_archived      : Mapped[datetime | None] = mapped_column('DateFirstArchived')
    date_last_archived       : Mapped[datetime | None] = mapped_column('DateLastArchived')
    acquisition_count        : Mapped[int]             = mapped_column('AcquisitionCount', default=0)
    dicom_file_count         : Mapped[int]             = mapped_column('DicomFileCount', default=0)
    non_dicom_file_count     : Mapped[int]             = mapped_column('NonDicomFileCount', default=0)
    md5_hash_dicom_only      : Mapped[str]             = mapped_column('md5sumDicomOnly')
    md5_hash_archive         : Mapped[str]             = mapped_column('md5sumArchive')
    creating_user            : Mapped[str]             = mapped_column('CreatingUser')
    scanner_manufacturer     : Mapped[str | None]      = mapped_column('ScannerManufacturer')
    scanner_model            : Mapped[str | None]      = mapped_column('ScannerModel')
    scanner_serial_number    : Mapped[str | None]      = mapped_column('ScannerSerialNumber')
    scanner_software_version : Mapped[str | None]      = mapped_column('ScannerSoftwareVersion')
    session_id               : Mapped[int | None]      = mapped_column('SessionID', ForeignKey('session.ID'))
    create_info              : Mapped[str | None]      = mapped_column('CreateInfo')

    source_path: Mapped[Path] = mapped_column('SourceLocation', StringPath)
    """
    The path of the source DICOM study directory from which this DICOM archive was imported.
    """

    path: Mapped[Path] = mapped_column('ArchiveLocation', StringPath)
    """
    The path of this DICOM archive relative to the LORIS DICOM archive directory.
    """

    series      : Mapped[list['db_dicom_archive_series.DbDicomArchiveSeries']] \
        = relationship('DbDicomArchiveSeries', back_populates='archive')
    files       : Mapped[list['db_dicom_archive_file.DbDicomArchiveFile']] \
        = relationship('DbDicomArchiveFile', back_populates='archive')
    mri_uploads : Mapped[list['db_mri_upload.DbMriUpload']] \
        = relationship('DbMriUpload', back_populates='dicom_archive')
    session     : Mapped['db_session.DbSession | None'] \
        = relationship('DbSession')
    mri_scan_protocol_identification_errors: Mapped[list['db_mri_scan_protocol_identification_error.DbMriScanProtocolIdentificationError']] \
        = relationship('DbMriScanProtocolIdentificationError', back_populates='dicom_archive')
    mri_scan_protocol_validation_errors: Mapped[list['db_mri_scan_protocol_validation_error.DbMriScanProtocolValidationError']] \
        = relationship('DbMriScanProtocolValidationError', back_populates='dicom_archive')

    mri_files: Mapped[list['db_file.DbFile']] = relationship('DbFile', back_populates='dicom_archive')
    """
    The volumetric MRI files (NIfTI or MINC) generated from this DICOM archive.
    """
