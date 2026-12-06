from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest
from loris_bids_utils.mri.sidecar import BidsMriSidecarJsonFile
from sqlalchemy.orm import Session

from lib.db.models.mri_protocol import DbMriProtocol
from lib.db.models.mri_protocol_check import DbMriProtocolCheck
from lib.db.models.mri_protocol_check_group import DbMriProtocolCheckGroup
from lib.db.models.mri_protocol_check_group_target import DbMriProtocolCheckGroupTarget
from lib.db.models.mri_protocol_group import DbMriProtocolGroup
from lib.db.models.mri_protocol_group_target import DbMriProtocolGroupTarget
from lib.db.models.mri_scan_type import DbMriScanType
from lib.db.models.mri_scanner import DbMriScanner
from lib.db.models.parameter_type import DbParameterType
from lib.db.models.session import DbSession
from lib.db.queries.mri_protocol_check import get_mri_protocol_checks_with_scan_info
from lib.db.queries.mri_protocol_group import get_mri_protocol_groups_with_session_info
from lib.env import Env
from lib.imaging_lib.nifti import NiftiSpatialInfo
from lib.imaging_lib.protocol_identification import (
    MriProtocolIdentificationError,
    identify_applicable_mri_protocol_group,
    identify_applicable_mri_protocols,
    identify_mri_scan_type,
)
from lib.imaging_lib.protocol_validation import (
    check_mri_protocol_value_range,
    validate_mri_scan_protocol,
    validate_mri_scan_protocol_value,
)


@pytest.fixture
def scan_session() -> DbSession:
    return DbSession(site_id=1)


@pytest.fixture
def scanner() -> DbMriScanner:
    return DbMriScanner(id=1)


def test_validate_mri_scan_protocol_value_without_constraints():
    assert validate_mri_scan_protocol_value('EchoTime', 'exclude', [], None) is None


@pytest.fixture
def scan_type(env: Env) -> DbMriScanType:
    scan_type = DbMriScanType(id=1, name='T1w')
    env.db.add(scan_type)
    return scan_type


def test_identification_fetches_applicable_protocols(
    env: Env, make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
):
    group = DbMriProtocolGroup(id=1, name='project')
    scan_type = DbMriScanType(id=1, name='T1w')
    protocol = DbMriProtocol(
        group=group, scan_type=scan_type, site_id=5, scanner_id=6,
        series_description_regex='t1', tr_min=Decimal('1000'),
    )
    env.db.add_all([
        protocol, DbMriProtocolGroupTarget(group=group, project_id=2, cohort_id=3, visit_label='V1'),
        DbMriProtocol(group=group, scan_type=DbMriScanType(id=2, name='T2w'), site_id=5, scanner_id=8),
    ])
    session = DbSession(project_id=2, cohort_id=3, site_id=5, visit_label='V1')
    scanner = DbMriScanner(id=6)
    sidecar = make_mri_sidecar({'SeriesDescription': 'T1w', 'RepetitionTime': 2})
    assert identify_mri_scan_type(
        env, session, scanner, sidecar, spatial_info,
    ) == (scan_type, protocol.group)

    assert identify_applicable_mri_protocol_group(env, session) is group
    assert list(identify_applicable_mri_protocols(group, session, scanner)) == [protocol]
    other_sidecar = make_mri_sidecar({'SeriesDescription': 'T2w', 'RepetitionTime': .5})
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_mri_scan_type(env, session, scanner, other_sidecar, spatial_info)
    assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'
    assert error.value.protocol_group is group

    session.project_id = 9
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_applicable_mri_protocol_group(env, session)
    assert str(error.value) == 'No protocol group targets this session.'
    assert error.value.protocol_group is None
    session.project_id = 2
    assert identify_applicable_mri_protocol_group(env, session) is group
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_applicable_mri_protocols(group, session, DbMriScanner(id=7))
    assert str(error.value) == 'No protocols apply to this site and scanner.'
    assert error.value.protocol_group is group


def test_validation_fetches_applicable_checks_and_aliases(
    env: Env, make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
):
    group = DbMriProtocolCheckGroup(id=1, name='project')
    other_group = DbMriProtocolCheckGroup(id=2, name='other project')
    scan_type = DbMriScanType(id=1, name='T1w')
    env.db.add_all([
        DbMriProtocolCheckGroupTarget(group=group, project_id=2, cohort_id=3, visit_label='V1'),
        DbMriProtocolCheckGroupTarget(group=other_group, project_id=4),
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='exclude', header='echo_time',
                           valid_min=Decimal('.01'), valid_max=Decimal('.02')),
        DbMriProtocolCheck(group=group, scan_type_id=2, severity='exclude', header='echo_time',
                           valid_max=Decimal('.001')),
        DbMriProtocolCheck(group=other_group, scan_type=scan_type, severity='exclude', header='echo_time',
                           valid_max=Decimal('.001')),
        DbParameterType(name='echo_time', alias='EchoTime'),
    ])
    session = DbSession(project_id=2, cohort_id=3, visit_label='V1')
    sidecar = make_mri_sidecar({'EchoTime': [.01, .03]})
    errors = validate_mri_scan_protocol(env, session, scan_type, sidecar, spatial_info)
    assert len(errors) == 1
    assert errors[0].header == 'echo_time' and errors[0].value == [.01, .03]
    assert errors[0].protocol_check.group is group
    assert errors[0].protocol_check is group.checks[0]
    assert validate_mri_scan_protocol(
        env, session, scan_type, make_mri_sidecar({'EchoTime': [.01, .02]}), spatial_info,
    ) == []
    session.project_id = 9
    assert validate_mri_scan_protocol(env, session, scan_type, sidecar, spatial_info) == []


def test_session_protocol_targets_and_equipment(db: Session):
    db.add_all([
        DbMriProtocolGroup(id=1, name='generic'),
        DbMriProtocolGroup(id=2, name='project'),
        DbMriProtocolGroup(id=3, name='cohort'),
        DbMriProtocolGroupTarget(protocol_group_id=1),
        DbMriProtocolGroupTarget(protocol_group_id=1, project_id=2),
        DbMriProtocolGroupTarget(protocol_group_id=2, project_id=3),
        DbMriProtocolGroupTarget(protocol_group_id=3, cohort_id=4, visit_label='V1'),
        DbMriProtocol(id=1, group_id=1, scan_type_id=1),
        DbMriProtocol(id=2, group_id=1, scan_type_id=1, site_id=5, scanner_id=6),
        DbMriProtocol(id=3, group_id=1, scan_type_id=1, site_id=5),
        DbMriProtocol(id=4, group_id=1, scan_type_id=1, scanner_id=6),
        DbMriProtocol(id=5, group_id=1, scan_type_id=1, site_id=5, scanner_id=7),
        DbMriProtocol(id=6, group_id=2, scan_type_id=1),
        DbMriProtocol(id=7, group_id=3, scan_type_id=1),
    ])
    assert {group.id for group in get_mri_protocol_groups_with_session_info(db, 2, 4, 'V1')} == {1, 3}
    assert [group.id for group in get_mri_protocol_groups_with_session_info(db, None, None, None)] == [1]
    group = db.get(DbMriProtocolGroup, 1)
    assert group is not None
    protocols = identify_applicable_mri_protocols(group, DbSession(site_id=5), DbMriScanner(id=6))
    assert {protocol.id for protocol in protocols} == {1, 2}


def test_protocol_checks_are_filtered_by_session_and_scan_type(db: Session):
    db.add_all([
        DbMriProtocolCheckGroup(id=1, name='generic'),
        DbMriProtocolCheckGroup(id=2, name='cohort'),
        DbMriProtocolCheckGroup(id=3, name='project'),
        DbMriProtocolCheckGroupTarget(group_id=1),
        DbMriProtocolCheckGroupTarget(group_id=1, project_id=2),
        DbMriProtocolCheckGroupTarget(group_id=2, cohort_id=4, visit_label='V1'),
        DbMriProtocolCheckGroupTarget(group_id=3, project_id=3),
        DbMriProtocolCheck(id=1, group_id=1, scan_type_id=1),
        DbMriProtocolCheck(id=2, group_id=2, scan_type_id=1),
        DbMriProtocolCheck(id=3, group_id=3, scan_type_id=1),
        DbMriProtocolCheck(id=4, group_id=1, scan_type_id=2),
    ])
    assert [c.id for c in get_mri_protocol_checks_with_scan_info(db, 2, 4, 'V1', 1)] == [1, 2]
    assert [c.id for c in get_mri_protocol_checks_with_scan_info(db, None, None, None, 1)] == [1]


@pytest.mark.parametrize(('value', 'minimum', 'maximum', 'expected'), [
    (None, None, None, True), (None, 1, None, False), (None, 0, 0, False), (0, 0, 0, True),
    (0, None, 1, True), (-1, 0, None, False), (1, None, 0, False), (2, 1, 2, True), (3, 1, 2, False),
    (2, 1, None, True), (2, None, 1, False),
    ([1], 1, 2, True), ([1, 2], 1, 2, True), ([1, 3], 1, 2, False), ([0, 2], 1, 2, False),
])
def test_check_mri_protocol_value_range(
    value: float | list[int | float] | None, minimum: float | None, maximum: float | None, expected: bool,
):
    assert check_mri_protocol_value_range(value, minimum, maximum) == expected


@pytest.mark.parametrize(('value', 'expected'), [
    (.01, True), (.03, False), ([.01, .02], True), ([.01, .03], False), (None, False),
])
def test_check_mri_protocol_value_range_with_scale(value: float | list[int | float] | None, expected: bool):
    assert check_mri_protocol_value_range(value, 10, 20, scale=1000) == expected


def test_identification_requires_configured_metadata(
    env: Env, scan_session: DbSession, scanner: DbMriScanner, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
):
    protocol = DbMriProtocol(
        group_id=1, scan_type=scan_type, tr_min=Decimal('1999'), tr_max=Decimal('2001'),
        te_min=Decimal('10'), te_max=Decimal('10'), ti_min=Decimal('900'), ti_max=Decimal('900'),
        xspace_min=128, xspace_max=128, xstep_min=Decimal('1'), xstep_max=Decimal('1'),
        slice_thickness_min=Decimal('2'), phase_encoding_direction='j-', echo_number='2',
        image_type="['ORIGINAL', 'PRIMARY']",
    )
    parameters: dict[str, Any] = {
        'RepetitionTime': 2, 'EchoTime': .01, 'InversionTime': .9,
        'SliceThickness': 2, 'PhaseEncodingDirection': 'j-', 'EchoNumber': 2,
        'ImageType': ['ORIGINAL', 'PRIMARY'],
    }
    protocol.group = DbMriProtocolGroup(id=1, name='protocol')
    env.db.add_all([protocol, DbMriProtocolGroupTarget(group=protocol.group)])
    assert identify_mri_scan_type(
        env, scan_session, scanner, make_mri_sidecar(parameters), spatial_info,
    ) == (scan_type, protocol.group)
    for key in parameters:
        sidecar = make_mri_sidecar({k: v for k, v in parameters.items() if k != key})
        with pytest.raises(MriProtocolIdentificationError) as error:
            identify_mri_scan_type(env, scan_session, scanner, sidecar, spatial_info)
        assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'


@pytest.mark.parametrize(('echo_time', 'matches'), [
    (.01, True), ([.01, .02], True), ([.01, .03], False), ([.005, .02], False),
])
def test_all_echo_times_must_match_identification_range(
    env: Env, scan_session: DbSession, scanner: DbMriScanner, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile],
    spatial_info: NiftiSpatialInfo, echo_time: float | list[float], matches: bool,
):
    protocol = DbMriProtocol(
        group=DbMriProtocolGroup(id=1, name='echoes'), scan_type=scan_type,
        te_min=Decimal('10'), te_max=Decimal('20'),
    )
    sidecar = make_mri_sidecar({'EchoTime': echo_time})
    env.db.add_all([protocol, DbMriProtocolGroupTarget(group=protocol.group)])
    if matches:
        assert identify_mri_scan_type(env, scan_session, scanner, sidecar, spatial_info) == (scan_type, protocol.group)
    else:
        with pytest.raises(MriProtocolIdentificationError) as error:
            identify_mri_scan_type(env, scan_session, scanner, sidecar, spatial_info)
        assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'
    assert sidecar.data['EchoTime'] == echo_time


@pytest.mark.parametrize(('echo_times', 'matches'), [
    ([.01, .02], True), ([.01, .03], False), ([.005, .02], False),
])
def test_each_echo_must_match_an_allowed_validation_range(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile],
    spatial_info: NiftiSpatialInfo, echo_times: list[float], matches: bool,
):
    group = DbMriProtocolCheckGroup(id=1, name='echoes')
    protocol_checks = [
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='exclude', header='echo_time',
                           valid_min=Decimal(str(echo)), valid_max=Decimal(str(echo)))
        for echo in (.01, .02)
    ]
    env.db.add_all([
        *protocol_checks, DbMriProtocolCheckGroupTarget(group=group),
        DbParameterType(name='echo_time', alias='EchoTime'),
    ])
    errors = validate_mri_scan_protocol(
        env, scan_session, scan_type, make_mri_sidecar({'EchoTime': echo_times}), spatial_info,
    )
    assert (errors == []) == matches
    if errors:
        assert errors[0].value == echo_times


@pytest.mark.parametrize('value', ['2', True, ['2'], 'T1w'])
def test_numeric_validation_requires_numbers(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile],
    spatial_info: NiftiSpatialInfo, value: Any,
):
    protocol_checks = [DbMriProtocolCheck(
        group=DbMriProtocolCheckGroup(id=1, name='numbers'), scan_type=scan_type, severity='exclude',
        header='value', valid_min=Decimal('1'), valid_max=Decimal('3'),
    )]
    env.db.add_all([*protocol_checks, DbMriProtocolCheckGroupTarget(group=protocol_checks[0].group)])
    errors = validate_mri_scan_protocol(env, scan_session, scan_type, make_mri_sidecar({'value': value}), spatial_info)
    assert len(errors) == 1 and errors[0].value == value


def test_database_zero_bounds_remain_unrestricted(
    env: Env, scan_session: DbSession, scanner: DbMriScanner, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
):
    protocol = DbMriProtocol(
        group=DbMriProtocolGroup(id=1, name='unrestricted'), scan_type_id=1,
        te_min=Decimal('0'), te_max=Decimal('0'), time_min=0, time_max=0,
    )
    env.db.add_all([protocol, DbMriProtocolGroupTarget(group=protocol.group)])
    assert identify_mri_scan_type(
        env, scan_session, scanner, make_mri_sidecar({}), spatial_info,
    ) == (scan_type, protocol.group)
    protocol_checks = [DbMriProtocolCheck(
        group=DbMriProtocolCheckGroup(id=1, name='unrestricted'), scan_type=scan_type, severity='exclude',
        header='EchoTime', valid_min=Decimal('0'), valid_max=Decimal('0'),
    )]
    env.db.add_all([*protocol_checks, DbMriProtocolCheckGroupTarget(group=protocol_checks[0].group)])
    assert validate_mri_scan_protocol(
        env, scan_session, scan_type, make_mri_sidecar({'EchoTime': .01}), spatial_info,
    ) == []


def test_protocol_identification_ambiguity(
    env: Env, scan_session: DbSession, scanner: DbMriScanner,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
):
    group = DbMriProtocolGroup(id=1, name='protocol')
    scan_type = DbMriScanType(id=1, name='T1w')
    other_scan_type = DbMriScanType(id=2, name='T2w')
    protocol = DbMriProtocol(group=group, scan_type=scan_type, scan_type_id=1, series_description_regex='t1')
    other = DbMriProtocol(group=group, scan_type=other_scan_type, scan_type_id=2, series_description_regex='t2')
    parameters = {'SeriesDescription': 'T1w'}
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_applicable_mri_protocol_group(env, scan_session)
    assert str(error.value) == 'No protocol group targets this session.'
    env.db.add_all([protocol, other, DbMriProtocolGroupTarget(group=group)])
    assert identify_applicable_mri_protocol_group(env, scan_session) is group
    sidecar = make_mri_sidecar(parameters)
    assert list(identify_applicable_mri_protocols(group, scan_session, scanner)) == [protocol, other]
    assert identify_mri_scan_type(env, scan_session, scanner, sidecar, spatial_info) == (scan_type, protocol.group)
    duplicate = DbMriProtocol(group=group, scan_type=scan_type, series_description_regex='t1')
    env.db.add(duplicate)
    matches = identify_applicable_mri_protocols(group, scan_session, scanner)
    assert list(matches) == [protocol, other, duplicate]
    assert identify_mri_scan_type(env, scan_session, scanner, sidecar, spatial_info) == (scan_type, protocol.group)
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_mri_scan_type(env, scan_session, scanner, make_mri_sidecar({}), spatial_info)
    assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'
    assert error.value.protocol_group is group
    other.series_description_regex = 't1'
    matches = identify_applicable_mri_protocols(group, scan_session, scanner)
    assert set(matches) == {protocol, other, duplicate}
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_mri_scan_type(env, scan_session, scanner, sidecar, spatial_info)
    assert str(error.value) == 'Matching protocols identify multiple scan types.'
    assert error.value.protocol_group is group
    other.group = DbMriProtocolGroup(id=2, name='other')
    env.db.add(DbMriProtocolGroupTarget(group=other.group))
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_applicable_mri_protocol_group(env, scan_session)
    assert str(error.value) == 'Multiple protocol groups target this session.'
    assert error.value.protocol_group is None


def test_targeted_empty_group_has_no_applicable_protocols(
    env: Env, scan_session: DbSession, scanner: DbMriScanner, spatial_info: NiftiSpatialInfo,
):
    group = DbMriProtocolGroup(name='empty')
    env.db.add(DbMriProtocolGroupTarget(group=group))
    assert identify_applicable_mri_protocol_group(env, scan_session) is group
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_applicable_mri_protocols(group, scan_session, scanner)
    assert str(error.value) == 'No protocols apply to this site and scanner.'
    assert error.value.protocol_group is group


@pytest.mark.parametrize(('description', 'repetition_time', 'matches'), [
    ('T1w', 6, True), ('T1w', 2, False), ('T2w', 6, False), ('T2w', 2, False),
    (None, 6, False), ('T1w', None, False),
])
def test_identification_requires_both_regex_and_ranges(
    env: Env, scan_session: DbSession, scanner: DbMriScanner, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
    description: str | None, repetition_time: int | None, matches: bool,
):
    protocol = DbMriProtocol(
        group=DbMriProtocolGroup(id=1, name='protocol'), scan_type=scan_type,
        series_description_regex='t1', tr_min=Decimal('5000'),
    )
    data: dict[str, Any] = {}
    if description is not None:
        data['SeriesDescription'] = description
    if repetition_time is not None:
        data['RepetitionTime'] = repetition_time
    env.db.add_all([protocol, DbMriProtocolGroupTarget(group=protocol.group)])
    if matches:
        assert identify_mri_scan_type(
            env, scan_session, scanner, make_mri_sidecar(data), spatial_info,
        ) == (scan_type, protocol.group)
    else:
        with pytest.raises(MriProtocolIdentificationError) as error:
            identify_mri_scan_type(env, scan_session, scanner, make_mri_sidecar(data), spatial_info)
        assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'


def test_validation_aliases_ranges_regex_and_severities(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
):
    group = DbMriProtocolCheckGroup(id=1, name='checks')
    protocol_checks = [
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='exclude',
                           header='repetition_time', valid_min=Decimal('1'), valid_max=Decimal('2')),
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='exclude',
                           header='repetition_time', valid_min=Decimal('3'), valid_max=Decimal('4')),
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='warning',
                           header='SeriesDescription', valid_regex='t1'),
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='warning',
                           header='SeriesDescription', valid_regex='t2'),
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='exclude',
                           header='Missing', valid_regex='required'),
    ]
    env.db.add_all([
        *protocol_checks, DbMriProtocolCheckGroupTarget(group=group),
        DbParameterType(name='repetition_time', alias='RepetitionTime'),
    ])
    sidecar = make_mri_sidecar({'RepetitionTime': 5, 'SeriesDescription': 'DWI'})
    result = validate_mri_scan_protocol(env, scan_session, scan_type, sidecar, spatial_info)
    assert len(result) == 2
    excluded, warning = result
    assert excluded.severity == 'exclude'
    assert excluded.header == 'repetition_time' and excluded.value == 5
    assert excluded.protocol_check.group is group
    assert excluded.ranges == [(1., 2.), (3., 4.)] and excluded.regexes == []
    assert warning.severity == 'warning' and warning.regexes == ['t1', 't2']
    assert warning.protocol_check.group is group
    sidecar = make_mri_sidecar({'RepetitionTime': 3.5, 'SeriesDescription': 'T2w'})
    assert validate_mri_scan_protocol(env, scan_session, scan_type, sidecar, spatial_info) == []
    assert sidecar.data == {'RepetitionTime': 3.5, 'SeriesDescription': 'T2w'}
    assert validate_mri_scan_protocol(env, scan_session, scan_type, make_mri_sidecar({}), spatial_info) == []


@pytest.mark.parametrize('header', ['echo_time', 'EchoTime'])
@pytest.mark.parametrize(('data', 'fails'), [
    ({'EchoTime': .015}, False), ({'EchoTime': .03}, True), ({'EchoTime': None}, True),
    ({}, False), ({'echo_time': .03}, False),
])
def test_validation_resolves_configured_headers_to_bids(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
    header: str, data: dict[str, Any], fails: bool,
):
    group = DbMriProtocolCheckGroup(id=1, name='checks')
    env.db.add_all([
        DbMriProtocolCheckGroupTarget(group=group),
        DbMriProtocolCheck(
            group=group, scan_type=scan_type, severity='exclude', header=header,
            valid_min=Decimal('.01'), valid_max=Decimal('.02'),
        ),
        DbParameterType(name='echo_time', alias='EchoTime'),
    ])
    sidecar = make_mri_sidecar(data)

    errors = validate_mri_scan_protocol(env, scan_session, scan_type, sidecar, spatial_info)

    assert len(errors) == int(fails)
    for error in errors:
        assert error.header == header
        assert error.protocol_check.group is group
        assert error.value == data['EchoTime']
    assert sidecar.data == data


@pytest.mark.parametrize('reverse_order', [False, True])
def test_validation_requires_both_range_and_regex_to_pass(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
    reverse_order: bool,
):
    group = DbMriProtocolCheckGroup(id=1, name='checks')
    protocol_checks = [
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='warning', header='EchoNumber',
                           valid_min=Decimal('1'), valid_max=Decimal('3')),
        DbMriProtocolCheck(group=group, scan_type=scan_type, severity='warning',
                           header='EchoNumber', valid_regex='^2'),
    ]
    range_check, regex_check = protocol_checks
    if reverse_order:
        protocol_checks.reverse()
    protocol_checks.insert(0, DbMriProtocolCheck(
        group=group, scan_type=scan_type, severity='warning', header='EchoNumber',
    ))
    env.db.add_all([*protocol_checks, DbMriProtocolCheckGroupTarget(group=group)])
    assert validate_mri_scan_protocol(
        env, scan_session, scan_type, make_mri_sidecar({'EchoNumber': 2}), spatial_info,
    ) == []
    regex_errors = validate_mri_scan_protocol(
        env, scan_session, scan_type, make_mri_sidecar({'EchoNumber': 1}), spatial_info,
    )
    assert len(regex_errors) == 1
    assert regex_errors[0].protocol_check is regex_check
    range_errors = validate_mri_scan_protocol(
        env, scan_session, scan_type, make_mri_sidecar({'EchoNumber': 20}), spatial_info,
    )
    assert len(range_errors) == 1
    assert range_errors[0].protocol_check is range_check


def test_identification_geometry_comes_from_nifti_header(
    env: Env, scan_session: DbSession, scanner: DbMriScanner, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile],
    spatial_info: NiftiSpatialInfo,
):
    from dataclasses import replace

    sidecar = make_mri_sidecar({'xspace': 1, 'xstep': 99, 'time': 1})
    geometry = replace(spatial_info, time=10)
    protocol = DbMriProtocol(
        group=DbMriProtocolGroup(id=1, name='geometry'), scan_type_id=1,
        xspace_min=128, xspace_max=128, xstep_min=Decimal('1'), xstep_max=Decimal('1'),
        time_min=10, time_max=10,
    )
    env.db.add_all([protocol, DbMriProtocolGroupTarget(group=protocol.group)])
    assert identify_mri_scan_type(
        env, scan_session, scanner, sidecar, geometry,
    ) == (scan_type, protocol.group)
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_mri_scan_type(env, scan_session, scanner, sidecar, replace(geometry, xspace=64))
    assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'
    assert error.value.protocol_group is protocol.group
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_mri_scan_type(env, scan_session, scanner, sidecar, replace(geometry, xstep=2))
    assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'
    assert error.value.protocol_group is protocol.group
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_mri_scan_type(env, scan_session, scanner, sidecar, replace(geometry, time=None))
    assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'
    assert error.value.protocol_group is protocol.group

    assert sidecar.data == {'xspace': 1, 'xstep': 99, 'time': 1}


@pytest.mark.parametrize('with_sidecar', [False, True])
def test_validation_geometry_comes_from_nifti_header(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile],
    spatial_info: NiftiSpatialInfo, with_sidecar: bool,
):
    from dataclasses import replace

    sidecar = make_mri_sidecar({'xspace': 1, 'xstep': 99, 'time': 1}) if with_sidecar else None
    geometry = replace(spatial_info, time=10)
    protocol_checks = [DbMriProtocolCheck(
        group=DbMriProtocolCheckGroup(id=1, name='geometry'), scan_type=scan_type, severity='exclude',
        header='xspace', valid_min=Decimal('100'),
    )]
    env.db.add_all([*protocol_checks, DbMriProtocolCheckGroupTarget(group=protocol_checks[0].group)])
    assert validate_mri_scan_protocol(env, scan_session, scan_type, sidecar, geometry) == []
    errors = validate_mri_scan_protocol(env, scan_session, scan_type, sidecar, replace(geometry, xspace=64))
    assert len(errors) == 1 and errors[0].value == 64
    if sidecar is not None:
        assert sidecar.data == {'xspace': 1, 'xstep': 99, 'time': 1}


def test_identification_rejects_missing_required_metadata(
    env: Env, scan_session: DbSession, scanner: DbMriScanner, scan_type: DbMriScanType, spatial_info: NiftiSpatialInfo,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile],
):
    sidecar = make_mri_sidecar({})
    protocol = DbMriProtocol(
        group=DbMriProtocolGroup(id=1, name='metadata'), scan_type_id=1, tr_min=Decimal('1000'),
    )
    env.db.add_all([protocol, DbMriProtocolGroupTarget(group=protocol.group)])
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_mri_scan_type(env, scan_session, scanner, sidecar, spatial_info)
    assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'
    assert error.value.protocol_group is protocol.group
    protocol.series_description_regex = 't1'
    with pytest.raises(MriProtocolIdentificationError) as error:
        identify_mri_scan_type(env, scan_session, scanner, sidecar, spatial_info)
    assert str(error.value) == 'No applicable protocols match the scan metadata and geometry.'
    assert error.value.protocol_group is protocol.group


def test_validation_skips_metadata_checks_without_sidecar(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType, spatial_info: NiftiSpatialInfo,
):
    protocol_check = DbMriProtocolCheck(
        group=DbMriProtocolCheckGroup(id=1, name='metadata'), scan_type=scan_type, severity='warning',
        header='SeriesDescription', valid_regex='t1',
    )
    env.db.add_all([protocol_check, DbMriProtocolCheckGroupTarget(group=protocol_check.group)])
    assert validate_mri_scan_protocol(env, scan_session, scan_type, None, spatial_info) == []


@pytest.mark.parametrize(('value', 'failed_group_ids'), [
    (1.5, {2}), (2.5, {1}), (3, set[int]()), (4.5, {1, 2}), ([1.5, 2.5], {1, 2}),
])
def test_validation_requires_each_groups_ranges(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
    value: float | list[float], failed_group_ids: set[int],
):
    groups = [DbMriProtocolCheckGroup(id=1, name='first'), DbMriProtocolCheckGroup(id=2, name='second')]
    allowed_ranges = {1: [(1, 2), (3, 4)], 2: [(2, 3), (5, 6)]}
    for group in groups:
        env.db.add(DbMriProtocolCheckGroupTarget(group=group))
        env.db.add_all([
            DbMriProtocolCheck(
                group=group, scan_type=scan_type, severity='exclude', header='EchoTime',
                valid_min=Decimal(minimum), valid_max=Decimal(maximum),
            )
            for minimum, maximum in allowed_ranges[group.id]
        ])

    errors = validate_mri_scan_protocol(
        env, scan_session, scan_type, make_mri_sidecar({'EchoTime': value}), spatial_info,
    )

    assert len(errors) == len(failed_group_ids)
    assert {error.protocol_check.group.id for error in errors} == failed_group_ids
    for error in errors:
        assert error.ranges == allowed_ranges[error.protocol_check.group.id]
        assert error.protocol_check is error.protocol_check.group.checks[0]
        assert error.regexes == []
        assert error.value == value


@pytest.mark.parametrize(('value', 'failed_group_ids'), [
    ('T1w', {2}), ('DWI', {1}), ('T2w', set[int]()), ('other', {1, 2}),
])
def test_validation_requires_each_groups_regexes(
    env: Env, scan_session: DbSession, scan_type: DbMriScanType,
    make_mri_sidecar: Callable[[dict[str, Any]], BidsMriSidecarJsonFile], spatial_info: NiftiSpatialInfo,
    value: str, failed_group_ids: set[int],
):
    groups = [DbMriProtocolCheckGroup(id=1, name='first'), DbMriProtocolCheckGroup(id=2, name='second')]
    allowed_regexes = {1: ['t1', 't2'], 2: ['t2', 'dwi']}
    for group in groups:
        env.db.add(DbMriProtocolCheckGroupTarget(group=group))
        env.db.add_all([
            DbMriProtocolCheck(
                group=group, scan_type=scan_type, severity='warning', header='SeriesDescription',
                valid_regex=regex,
            )
            for regex in allowed_regexes[group.id]
        ])

    errors = validate_mri_scan_protocol(
        env, scan_session, scan_type, make_mri_sidecar({'SeriesDescription': value}), spatial_info,
    )

    assert len(errors) == len(failed_group_ids)
    assert {error.protocol_check.group.id for error in errors} == failed_group_ids
    for error in errors:
        assert error.regexes == allowed_regexes[error.protocol_check.group.id]
        assert error.protocol_check is error.protocol_check.group.checks[0]
        assert error.ranges == []
        assert error.value == value
