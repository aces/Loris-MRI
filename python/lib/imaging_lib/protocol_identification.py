import re
from collections.abc import Sequence

from loris_bids_utils.mri.sidecar import BidsMriSidecarJsonFile
from loris_utils.iter import group_by, list_filter

from lib.db.models.mri_protocol import DbMriProtocol
from lib.db.models.mri_protocol_group import DbMriProtocolGroup
from lib.db.models.mri_scan_type import DbMriScanType
from lib.db.models.mri_scanner import DbMriScanner
from lib.db.models.session import DbSession
from lib.db.queries.mri_protocol_group import get_mri_protocol_groups_with_session_info
from lib.env import Env
from lib.imaging_lib.nifti import NiftiSpatialInfo
from lib.imaging_lib.protocol_validation import check_mri_protocol_value_range


class MriProtocolIdentificationError(Exception):
    """
    An MRI protocol identification failure.
    """

    def __init__(self, message: str, protocol_group: DbMriProtocolGroup | None = None):
        super().__init__(message)
        self.protocol_group = protocol_group


def identify_mri_scan_type(
    env: Env,
    session: DbSession,
    scanner: DbMriScanner,
    sidecar: BidsMriSidecarJsonFile,
    spatial_info: NiftiSpatialInfo,
) -> tuple[DbMriScanType, DbMriProtocolGroup]:
    """
    Identify the scan type of an MRI scan based on that scan information and the LORIS MRI
    protocols, or raise an exception if that scan type cannot be unambiguously identified.
    """

    applicable_protocol_group = identify_applicable_mri_protocol_group(env, session)

    applicable_protocols = identify_applicable_mri_protocols(applicable_protocol_group, session, scanner)

    matching_protocols = list_filter(
        applicable_protocols,
        lambda protocol: check_mri_scan_matches_protocol(protocol, sidecar, spatial_info),
    )

    matching_protocols_by_scan_type = group_by(matching_protocols, lambda protocol: protocol.scan_type)

    match list(matching_protocols_by_scan_type):
        case []:
            raise MriProtocolIdentificationError(
                'No applicable protocols match the scan metadata and geometry.', applicable_protocol_group,
            )
        case [scan_type]:
            return scan_type, applicable_protocol_group
        case _:
            raise MriProtocolIdentificationError(
                'Matching protocols identify multiple scan types.', applicable_protocol_group,
            )


def identify_applicable_mri_protocol_group(env: Env, session: DbSession) -> DbMriProtocolGroup:
    """
    Identify the LORIS MRI protocol group of a session, or raise an exception if an MRI protocol
    group cannot be unambiguously identified.
    """

    match get_mri_protocol_groups_with_session_info(env.db, session.project_id, session.cohort_id, session.visit_label):
        case []:
            raise MriProtocolIdentificationError('No protocol group targets this session.')
        case [group]:
            return group
        case _:
            raise MriProtocolIdentificationError('Multiple protocol groups target this session.')


def identify_applicable_mri_protocols(
    group: DbMriProtocolGroup,
    session: DbSession,
    scanner: DbMriScanner,
) -> Sequence[DbMriProtocol]:
    """
    Filter the LORIS MRI protocols of an MRI protocol scan group for a session and scanner, or raise
    an exception if no MRI protocol is applicable.
    """

    applicable_protocols = list_filter(
        group.protocols,
        lambda protocol: (
            (protocol.site_id is None and protocol.scanner_id is None)
            or (protocol.site_id == session.site_id and protocol.scanner_id == scanner.id)
        ),
    )

    if applicable_protocols == []:
        raise MriProtocolIdentificationError('No protocols apply to this site and scanner.', group)

    return applicable_protocols


def check_mri_scan_matches_protocol(
    protocol: DbMriProtocol,
    sidecar: BidsMriSidecarJsonFile,
    spatial_info: NiftiSpatialInfo,
) -> bool:
    """
    Check whether an MRI scan information matches a LORIS MRI protocol.
    """

    if protocol.series_description_regex:
        if not re.search(protocol.series_description_regex, sidecar.data.get('SeriesDescription', ''), re.IGNORECASE):
            return False

    if protocol.phase_encoding_direction:
        if sidecar.data.get('PhaseEncodingDirection') != protocol.phase_encoding_direction:
            return False

    if protocol.echo_number:
        if sidecar.data.get('EchoNumber') != int(protocol.echo_number):
            return False

    if protocol.image_type:
        # Existing protocol configurations store ImageType as a Python list string.
        if 'ImageType' not in sidecar.data or str(sidecar.data['ImageType']) != protocol.image_type:
            return False

    ranges = [
        (sidecar.data.get('RepetitionTime'), protocol.tr_min, protocol.tr_max, 1000),
        (sidecar.data.get('EchoTime'), protocol.te_min, protocol.te_max, 1000),
        (sidecar.data.get('InversionTime'), protocol.ti_min, protocol.ti_max, 1000),
        (sidecar.data.get('SliceThickness'), protocol.slice_thickness_min, protocol.slice_thickness_max, 1),
        (spatial_info.time, protocol.time_min, protocol.time_max, 1),
        (spatial_info.xspace, protocol.xspace_min, protocol.xspace_max, 1),
        (spatial_info.yspace, protocol.yspace_min, protocol.yspace_max, 1),
        (spatial_info.zspace, protocol.zspace_min, protocol.zspace_max, 1),
        (spatial_info.xstep, protocol.xstep_min, protocol.xstep_max, 1),
        (spatial_info.ystep, protocol.ystep_min, protocol.ystep_max, 1),
        (spatial_info.zstep, protocol.zstep_min, protocol.zstep_max, 1),
    ]

    for value, minimum, maximum, scale in ranges:
        # Existing database configurations use zero bounds to mean unrestricted.
        lower = float(minimum) if minimum else None
        upper = float(maximum) if maximum else None

        if not check_mri_protocol_value_range(value, lower, upper, scale=scale):
            return False

    return True
