from sqlalchemy.orm import Session

from lib.db.models.mri_protocol import DbMriProtocol
from lib.db.models.mri_protocol_check import DbMriProtocolCheck
from lib.db.models.mri_protocol_check_group import DbMriProtocolCheckGroup
from lib.db.models.mri_protocol_check_group_target import DbMriProtocolCheckGroupTarget
from lib.db.models.mri_protocol_group import DbMriProtocolGroup
from lib.db.models.mri_scan_protocol_identification_error import DbMriScanProtocolIdentificationError
from lib.db.models.mri_scan_protocol_validation_error import DbMriScanProtocolValidationError
from lib.db.models.mri_scan_type import DbMriScanType


def test_protocol_group_collections(db: Session):
    group = DbMriProtocolGroup(name='protocols')
    assert group.protocols == []
    assert group.scan_identification_errors == []

    scan_type = DbMriScanType(name='T1w')
    protocols = [DbMriProtocol(scan_type=scan_type), DbMriProtocol(scan_type=scan_type)]
    errors = [DbMriScanProtocolIdentificationError(), DbMriScanProtocolIdentificationError()]
    group.protocols.extend(protocols)
    group.scan_identification_errors.extend(errors)
    assert all(protocol.group is group for protocol in protocols)
    assert all(error.protocol_group is group for error in errors)

    ungrouped = DbMriScanProtocolIdentificationError()
    db.add_all([group, ungrouped])
    db.flush()
    db.expire_all()

    assert {protocol.id for protocol in group.protocols} == {protocol.id for protocol in protocols}
    assert {error.id for error in group.scan_identification_errors} == {error.id for error in errors}
    assert ungrouped.protocol_group is None

    group.scan_identification_errors.remove(errors[0])
    assert errors[0].protocol_group is None
    db.flush()
    db.expire_all()
    assert errors[0].protocol_group_id is None
    assert group.scan_identification_errors == [errors[1]]


def test_protocol_check_group_collections(db: Session):
    group = DbMriProtocolCheckGroup(name='checks')
    assert group.targets == []
    assert group.checks == []
    assert group.scan_validation_errors == []

    protocol_checks = [DbMriProtocolCheck(), DbMriProtocolCheck()]
    errors = [DbMriScanProtocolValidationError(), DbMriScanProtocolValidationError()]
    target = DbMriProtocolCheckGroupTarget()
    group.targets.append(target)
    group.checks.extend(protocol_checks)
    group.scan_validation_errors.extend(errors)
    assert all(protocol_check.group is group for protocol_check in protocol_checks)
    assert all(error.check_group is group for error in errors)
    assert target.group is group

    ungrouped = DbMriScanProtocolValidationError()
    db.add_all([group, ungrouped])
    db.flush()
    db.expire_all()

    assert {protocol_check.id for protocol_check in group.checks} == {
        protocol_check.id for protocol_check in protocol_checks
    }
    assert {error.id for error in group.scan_validation_errors} == {error.id for error in errors}
    assert ungrouped.check_group is None
    assert group.targets == [target]
    assert target.group_id == group.id
    assert all(protocol_check.scan_type is None for protocol_check in protocol_checks)

    group.scan_validation_errors.remove(errors[0])
    assert errors[0].check_group is None
    db.flush()
    db.expire_all()
    assert errors[0].protocol_check_group_id is None
    assert group.scan_validation_errors == [errors[1]]
