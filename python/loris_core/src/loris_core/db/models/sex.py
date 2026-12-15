from sqlalchemy.orm import Mapped, mapped_column

from loris_core.db.base import Base


class DbSex(Base):
    __tablename__ = 'sex'

    name : Mapped[str]        = mapped_column('Name', primary_key=True)
    color: Mapped[str | None] = mapped_column('Colour')
