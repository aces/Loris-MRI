from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.file_parameter as db_file_parameter
from loris_core.db.base import Base
from loris_core.db.decorators.int_bool import IntBool


class DbParameterType(Base):
    __tablename__ = 'parameter_type'

    id               : Mapped[int]          = mapped_column('ParameterTypeID', primary_key=True)
    name             : Mapped[str]          = mapped_column('Name', default='')
    alias            : Mapped[str | None]   = mapped_column('Alias')
    data_type        : Mapped[str | None]   = mapped_column('Type')
    description      : Mapped[str | None]   = mapped_column('Description')
    range_min        : Mapped[float | None] = mapped_column('RangeMin')
    range_max        : Mapped[float | None] = mapped_column('RangeMax')
    source_field     : Mapped[str | None]   = mapped_column('SourceField')
    source_from      : Mapped[str | None]   = mapped_column('SourceFrom')
    source_condition : Mapped[str | None]   = mapped_column('SourceCondition')
    queryable        : Mapped[bool | None]  = mapped_column('Queryable', IntBool, default=True)
    is_file          : Mapped[bool | None]  = mapped_column('IsFile', IntBool, default=False)

    file_parameters: Mapped[list['db_file_parameter.DbFileParameter']] \
        = relationship('DbFileParameter', back_populates='type')
