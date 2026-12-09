from sqlalchemy.orm import Mapped, mapped_column, relationship

import lib.db.models.mri_protocol as db_mri_protocol
import lib.db.models.mri_protocol_group_target as db_mri_protocol_group_target
import lib.db.models.mri_scan_protocol_identification_error as db_mri_scan_protocol_identification_error
from lib.db.base import Base


class DbMriProtocolGroup(Base):
    __tablename__ = 'mri_protocol_group'

    id   : Mapped[int] = mapped_column('MriProtocolGroupID', primary_key=True)
    name : Mapped[str] = mapped_column('Name')

    protocols: Mapped[list['db_mri_protocol.DbMriProtocol']] \
        = relationship('DbMriProtocol', back_populates='group')
    targets: Mapped[list['db_mri_protocol_group_target.DbMriProtocolGroupTarget']] \
        = relationship('DbMriProtocolGroupTarget', back_populates='group')
    scan_identification_errors: Mapped[list['db_mri_scan_protocol_identification_error.DbMriScanProtocolIdentificationError']] \
        = relationship('DbMriScanProtocolIdentificationError', back_populates='protocol_group')
