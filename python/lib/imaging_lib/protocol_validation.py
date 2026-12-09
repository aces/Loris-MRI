import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, cast

from loris_bids_utils.mri.sidecar import BidsMriSidecarJsonFile
from loris_utils.iter import group_by

from lib.db.models.mri_protocol_check import DbMriProtocolCheck
from lib.db.models.mri_scan_type import DbMriScanType
from lib.db.models.session import DbSession
from lib.db.queries.mri_protocol_check import get_mri_protocol_checks_with_scan_info
from lib.env import Env
from lib.imaging_lib.file_parameter import get_loris_to_bids_parameter_types_dict
from lib.imaging_lib.nifti import NiftiSpatialInfo, add_nifti_spatial_file_parameters


@dataclass(frozen=True)
class MriProtocolValidationError:
    """
    An MRI protocol validation error.
    """

    severity: Literal['warning', 'exclude']
    header: str
    value: Any
    ranges: list[tuple[float | None, float | None]]
    regexes: list[str]
    protocol_check: DbMriProtocolCheck

    def __str__(self) -> str:
        details = [f'{self.severity}: {self.header}={self.value!r}']
        if self.ranges:
            details.append(f"allowed ranges={self.ranges!r}")
        if self.regexes:
            details.append(f"allowed regexes={self.regexes!r}")
        details.append(f"check group={self.protocol_check.group_id}")
        return "; ".join(details)


def validate_mri_scan_protocol(
    env: Env,
    session: DbSession,
    scan_type: DbMriScanType,
    sidecar: BidsMriSidecarJsonFile | None,
    spatial_info: NiftiSpatialInfo,
) -> list[MriProtocolValidationError]:
    """
    Get the list of MRI protocol validation errors that apply to an MRI scan based on this scan
    information. That list may be empty if the scan has no validation error.
    """

    # Get the list of MRI protocol checks that apply to the scan.
    protocol_checks = get_mri_protocol_checks_with_scan_info(
        env.db, session.project_id, session.cohort_id, session.visit_label, scan_type.id,
    )

    # The MRI protocol check names are stored as LORIS names rather than BIDS names in the database.
    bids_header_aliases = get_loris_to_bids_parameter_types_dict(env)

    sidecar_data = sidecar.data if sidecar is not None else {}
    spatial_parameters: dict[str, Any] = {}
    add_nifti_spatial_file_parameters(spatial_info, spatial_parameters)

    protocol_check_groups = group_by(
        protocol_checks,
        lambda protocol_check: (protocol_check.group, protocol_check.header, protocol_check.severity),
    )

    validation_errors: list[MriProtocolValidationError] = []
    for (_, header, severity), parameter_protocol_checks in protocol_check_groups.items():
        if header is None or severity not in ('warning', 'exclude'):
            continue

        # Get the scan value for that protocol check from the BIDS or NIfTI information.
        if header in spatial_parameters:
            value = spatial_parameters[header]
        else:
            bids_header = bids_header_aliases.get(header, header)
            if bids_header not in sidecar_data:
                continue

            value = sidecar_data[bids_header]

        validation_error = validate_mri_scan_protocol_value(header, severity, parameter_protocol_checks, value)

        if validation_error is not None:
            validation_errors.append(validation_error)

    return validation_errors


def validate_mri_scan_protocol_value(
    header: str,
    severity: Literal['warning', 'exclude'],
    protocol_checks: Sequence[DbMriProtocolCheck],
    value: Any,
) -> MriProtocolValidationError | None:
    """
    Check whether an MRI scan value matches its applicable MRI protocol checks, and return an error
    if it does not.
    """

    range_checks = [check for check in protocol_checks if check.valid_min or check.valid_max]
    regex_checks = [check for check in protocol_checks if check.valid_regex]

    # Zero means unrestricted in the database.
    ranges = [
        (float(protocol_check.valid_min) if protocol_check.valid_min else None,
         float(protocol_check.valid_max) if protocol_check.valid_max else None)
        for protocol_check in range_checks
    ]

    regexes = [check.valid_regex for check in regex_checks if check.valid_regex]

    # Use the first failing check as a check error.
    if not check_mri_protocol_value_ranges(value, ranges):
        failing_check = range_checks[0]
    elif not check_mri_protocol_value_regexes(value, regexes):
        failing_check = regex_checks[0]
    else:
        return None

    # The MRI scan protocol validation error table only stores a single failing protocol check.
    return MriProtocolValidationError(severity, header, value, ranges, regexes, failing_check)


def check_mri_protocol_value_ranges(value: Any, ranges: Sequence[tuple[float | None, float | None]]) -> bool:
    """
    Check whether a value matches an MRI protocol check numeric ranges.
    """

    if not ranges:
        return True

    values = cast(list[object], value if isinstance(value, list) else [value])
    for item in values:
        if not isinstance(item, (int, float)) or isinstance(item, bool):
            return False
        if not any(check_mri_protocol_value_range(item, minimum, maximum) for minimum, maximum in ranges):
            return False

    return True


def check_mri_protocol_value_regexes(value: Any, regexes: Sequence[str]) -> bool:
    """
    Check whether a value matches an MRI protocol check regular expressions.
    """

    return not regexes or any(re.search(regex, str(value), re.IGNORECASE) for regex in regexes)


def check_mri_protocol_value_range(
    value: int | float | list[int | float] | None,
    minimum: int | float | None,
    maximum: int | float | None,
    scale: int | float = 1,
) -> bool:
    """
    Check whether a value is within an MRI protocol numeric range.
    """

    if minimum is None and maximum is None:
        return True

    if isinstance(value, list):
        return all(check_mri_protocol_value_range(item, minimum, maximum, scale=scale) for item in value)

    if value is None:
        return False

    value *= scale

    return (minimum is None or minimum <= value) and (maximum is None or value <= maximum)
