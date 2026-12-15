
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session as Database

from loris_core.db.models.dicom_archive import DbDicomArchive
from loris_core.db.models.dicom_archive_file import DbDicomArchiveFile
from loris_core.db.models.dicom_archive_series import DbDicomArchiveSeries


def try_get_dicom_archive_with_id(db: Database, dicom_archive_id: int) -> DbDicomArchive | None:
    """
    Get a DICOM archive from the database using its ID, or return `None` if no DICOM archive is
    found.
    """

    return db.execute(select(DbDicomArchive)
        .where(DbDicomArchive.id == dicom_archive_id)
    ).scalar_one_or_none()


def try_get_dicom_archive_with_patient_name(db: Database, patient_name: str) -> DbDicomArchive | None:
    """
    Get a DICOM archive from the database using its patient name, or return `None` if no DICOM
    archive is found.
    """

    return db.execute(select(DbDicomArchive)
        .where(DbDicomArchive.patient_name == patient_name)
    ).scalar_one_or_none()


def try_get_dicom_archive_with_archive_path(db: Database, archive_path: Path) -> DbDicomArchive | None:
    """
    Get a DICOM archive from the database using its archive path, or return `None` if no DICOM
    archive is found.
    """

    return db.execute(select(DbDicomArchive)
        .where(DbDicomArchive.path.like(f'%{archive_path}%'))
    ).scalar_one_or_none()


def try_get_dicom_archive_with_study_instance_uid(db: Database, study_instance_uid: str) -> DbDicomArchive | None:
    """
    Get a DICOM archive from the database using its study instance UID, or return `None` if no DICOM
    archive is found.
    """

    return db.execute(select(DbDicomArchive)
        .where(DbDicomArchive.study_instance_uid == study_instance_uid)
    ).scalar_one_or_none()


def delete_dicom_archive_file_series(db: Database, dicom_archive: DbDicomArchive):
    """
    Delete from the database all the DICOM archive files and series associated with a DICOM
    archive.
    """

    db.execute(delete(DbDicomArchiveFile)
        .where(DbDicomArchiveFile.archive_id == dicom_archive.id))

    db.execute(delete(DbDicomArchiveSeries)
        .where(DbDicomArchiveSeries.archive_id == dicom_archive.id))


def try_get_dicom_archive_series_with_series_uid_echo_time(
    db: Database,
    series_uid: str,
    echo_time: float,
) -> DbDicomArchiveSeries | None:
    """
    Get a DICOM archive series from the database using its series UID and echo time, or return
    `None` if no DICOM archive series is found.
    """

    return db.execute(select(DbDicomArchiveSeries)
        .where(DbDicomArchiveSeries.series_uid == series_uid)
        .where(DbDicomArchiveSeries.echo_time  == echo_time)
    ).scalar_one_or_none()
