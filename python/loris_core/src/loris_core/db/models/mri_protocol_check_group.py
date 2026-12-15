from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.mri_protocol_check as db_mri_protocol_check
import loris_core.db.models.mri_scan_protocol_validation_error as db_mri_scan_protocol_validation_error
from loris_core.db.base import Base


class DbMriProtocolCheckGroup(Base):
    __tablename__ = 'mri_protocol_checks_group'

    id  : Mapped[int] = mapped_column('MriProtocolChecksGroupID', primary_key=True)
    name: Mapped[str] = mapped_column('Name')

    protocol_check: Mapped['db_mri_protocol_check.DbMriProtocolCheck'] \
        = relationship('DbMriProtocolCheck', back_populates='protocol_check_group')
    scan_protocol_validation_errors: Mapped['db_mri_scan_protocol_validation_error.DbMriScanProtocolValidationError'] \
        = relationship('DbMriScanProtocolValidationError', back_populates='protocol_check_group')
