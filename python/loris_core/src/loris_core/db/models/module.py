from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.permission as db_permission
from loris_core.db.base import Base
from loris_core.db.decorators.y_n_bool import YNBool


class DbModule(Base):
    __tablename__ = 'modules'

    id     : Mapped[int]  = mapped_column('ID', primary_key=True)
    name   : Mapped[str]  = mapped_column('Name', unique=True)
    active : Mapped[bool] = mapped_column('Active', YNBool)

    permissions: Mapped[list['db_permission.DbPermission']] = relationship('DbPermission', back_populates='module')
