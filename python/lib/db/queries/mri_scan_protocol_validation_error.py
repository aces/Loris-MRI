from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session as Database

from lib.db.models.mri_scan_protocol_validation_error import DbMriScanProtocolValidationError


def get_scan_protocol_validation_errors_with_unique_series_combination(
    db: Database,
    series_uid: str,
    echo_time: str | None,
    echo_number: str | None,
    phase_encoding_direction: str | None
) -> Sequence[DbMriScanProtocolValidationError]:
    """
    Get all MRI scan protocol validation errors from the database using the file's
    SeriesInstanceUID, echo time, echo number and phase encoding direction.
    """

    return db.execute(select(DbMriScanProtocolValidationError)
        .where(DbMriScanProtocolValidationError.series_uid == series_uid)
        .where(DbMriScanProtocolValidationError.echo_time == echo_time)
        .where(DbMriScanProtocolValidationError.echo_number == echo_number)
        .where(DbMriScanProtocolValidationError.phase_encoding_direction == phase_encoding_direction)
    ).scalars().all()


def try_get_matching_mri_scan_protocol_validation_error(
    db: Database,
    dicom_archive_id: int | None,
    series_uid: str | None,
    echo_time: float | None,
    echo_number: str | None,
    phase_encoding_direction: str | None,
    scan_type_id: int,
    severity: str,
    header: str,
    value: str | None,
    valid_range: str | None,
    valid_regex: str | None,
    protocol_check_group_id: int | None,
) -> DbMriScanProtocolValidationError | None:
    """
    Get an MRI scan protocol validation error from the database using the provided information,
    or return `None` if no scan protocol validation error is found.
    """

    return db.execute(select(DbMriScanProtocolValidationError)
        .where(DbMriScanProtocolValidationError.dicom_archive_id == dicom_archive_id)
        .where(DbMriScanProtocolValidationError.series_uid == series_uid)
        .where(DbMriScanProtocolValidationError.echo_time == echo_time)
        .where(DbMriScanProtocolValidationError.echo_number == echo_number)
        .where(DbMriScanProtocolValidationError.phase_encoding_direction == phase_encoding_direction)
        .where(DbMriScanProtocolValidationError.scan_type_id == scan_type_id)
        .where(DbMriScanProtocolValidationError.severity == severity)
        .where(DbMriScanProtocolValidationError.header == header)
        .where(DbMriScanProtocolValidationError.value == value)
        .where(DbMriScanProtocolValidationError.valid_range == valid_range)
        .where(DbMriScanProtocolValidationError.valid_regex == valid_regex)
        .where(DbMriScanProtocolValidationError.protocol_check_group_id == protocol_check_group_id)
    ).scalars().first()
