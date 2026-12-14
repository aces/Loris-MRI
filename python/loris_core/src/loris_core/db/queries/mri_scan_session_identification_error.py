from sqlalchemy import select
from sqlalchemy.orm import Session as Database

from loris_core.db.models.mri_scan_session_identification_error import DbMriScanSessionIdentificationError


def try_get_matching_mri_scan_session_identification_error(
    db: Database,
    dicom_archive_id: int | None,
    series_uid: str | None,
    echo_time: float | None,
    patient_name: str | None,
    reason: str,
) -> DbMriScanSessionIdentificationError | None:
    """
    Get an MRI scan session identification error from the database using the provided
    information, or return `None` if no session identification error is found.
    """

    return db.execute(select(DbMriScanSessionIdentificationError)
        .where(DbMriScanSessionIdentificationError.dicom_archive_id == dicom_archive_id)
        .where(DbMriScanSessionIdentificationError.series_uid == series_uid)
        .where(DbMriScanSessionIdentificationError.echo_time == echo_time)
        .where(DbMriScanSessionIdentificationError.patient_name == patient_name)
        .where(DbMriScanSessionIdentificationError.reason == reason)
    ).scalars().first()
