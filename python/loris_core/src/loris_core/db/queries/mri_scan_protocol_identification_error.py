from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session as Database

from loris_core.db.models.mri_scan_protocol_identification_error import DbMriScanProtocolIdentificationError


def get_scan_protocol_identification_errors_with_unique_series_combination(
    db: Database,
    series_uid: str,
    echo_time: str | None,
    echo_number: str | None,
    phase_encoding_direction: str | None
) -> Sequence[DbMriScanProtocolIdentificationError]:
    """
    Get all MRI scan protocol identification errors from the database using the file's
    SeriesInstanceUID, echo time, echo number and phase encoding direction.
    """

    return db.execute(select(DbMriScanProtocolIdentificationError)
        .where(DbMriScanProtocolIdentificationError.series_uid == series_uid)
        .where(DbMriScanProtocolIdentificationError.te_range == echo_time)
        .where(DbMriScanProtocolIdentificationError.echo_number == echo_number)
        .where(DbMriScanProtocolIdentificationError.phase_encoding_direction == phase_encoding_direction)
    ).scalars().all()


def try_get_matching_mri_scan_protocol_identification_error(
    db: Database,
    dicom_archive_id: int | None,
    series_uid: str | None,
    echo_time: str | None,
    echo_number: str | None,
    phase_encoding_direction: str | None,
) -> DbMriScanProtocolIdentificationError | None:
    """
    Get an MRI scan protocol identification error from the database using the provided
    information, or return `None` if no error is found.
    """

    return db.execute(select(DbMriScanProtocolIdentificationError)
        .where(DbMriScanProtocolIdentificationError.dicom_archive_id == dicom_archive_id)
        .where(DbMriScanProtocolIdentificationError.series_uid == series_uid)
        .where(DbMriScanProtocolIdentificationError.te_range == echo_time)
        .where(DbMriScanProtocolIdentificationError.echo_number == echo_number)
        .where(DbMriScanProtocolIdentificationError.phase_encoding_direction == phase_encoding_direction)
    ).scalars().first()
