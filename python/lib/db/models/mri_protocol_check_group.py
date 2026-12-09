from sqlalchemy.orm import Mapped, mapped_column, relationship

import lib.db.models.mri_protocol_check as db_mri_protocol_check
import lib.db.models.mri_protocol_check_group_target as db_mri_protocol_check_group_target
import lib.db.models.mri_scan_protocol_validation_error as db_mri_scan_protocol_validation_error
from lib.db.base import Base


class DbMriProtocolCheckGroup(Base):
    __tablename__ = 'mri_protocol_checks_group'

    id   : Mapped[int] = mapped_column('MriProtocolChecksGroupID', primary_key=True)
    name : Mapped[str] = mapped_column('Name')

    targets: Mapped[list['db_mri_protocol_check_group_target.DbMriProtocolCheckGroupTarget']] \
        = relationship('DbMriProtocolCheckGroupTarget', back_populates='group')
    checks: Mapped[list['db_mri_protocol_check.DbMriProtocolCheck']] \
        = relationship('DbMriProtocolCheck', back_populates='group')
    scan_validation_errors: Mapped[list['db_mri_scan_protocol_validation_error.DbMriScanProtocolValidationError']] \
        = relationship('DbMriScanProtocolValidationError', back_populates='check_group')
