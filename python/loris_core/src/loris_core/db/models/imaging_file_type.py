from sqlalchemy.orm import Mapped, mapped_column

from loris_core.db.base import Base


class DbImagingFileType(Base):
    __tablename__ = 'ImagingFileTypes'

    name        : Mapped[str]        = mapped_column('type', primary_key=True)
    description : Mapped[str | None] = mapped_column('description')
