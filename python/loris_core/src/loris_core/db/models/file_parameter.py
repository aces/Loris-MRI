from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.file as db_file
import loris_core.db.models.parameter_type as db_parameter_type
from loris_core.db.base import Base
from loris_core.db.decorators.int_datetime import IntDatetime


class DbFileParameter(Base):
    __tablename__ = 'parameter_file'

    id          : Mapped[int]        = mapped_column('ParameterFileID', primary_key=True)
    file_id     : Mapped[int]        = mapped_column('FileID', ForeignKey('files.FileID'))
    type_id     : Mapped[int]        = mapped_column('ParameterTypeID', ForeignKey('parameter_type.ParameterTypeID'))
    value       : Mapped[str | None] = mapped_column('Value')
    insert_time : Mapped[datetime]   = mapped_column('InsertTime', IntDatetime, default=datetime.fromtimestamp(0))

    file: Mapped['db_file.DbFile'] \
        = relationship('DbFile', back_populates='parameters')
    type: Mapped['db_parameter_type.DbParameterType'] \
        = relationship('DbParameterType', back_populates='file_parameters')
