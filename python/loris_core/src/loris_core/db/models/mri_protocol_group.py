from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.mri_scan_protocol_identification_error as db_mri_scan_protocol_identification_error
from loris_core.db.base import Base


class DbMriProtocolGroup(Base):
    __tablename__ = 'mri_protocol_group'

    id   : Mapped[int] = mapped_column('MriProtocolGroupID', primary_key=True)
    name : Mapped[str] = mapped_column('Name')

    scan_protocol_identification_errors: Mapped['db_mri_scan_protocol_identification_error.DbMriScanProtocolIdentificationError'] \
        = relationship('DbMriScanProtocolIdentificationError', back_populates='protocol_group')
