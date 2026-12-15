from datetime import datetime
from pathlib import Path

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.physio_file as db_physio_file
from loris_core.db.base import Base
from loris_core.db.decorators.string_path import StringPath


class DbPhysioFileArchive(Base):
    __tablename__ = 'physiological_archive'

    id             : Mapped[int]      = mapped_column('PhysiologicalArchiveID', primary_key=True)
    physio_file_id : Mapped[int]      = mapped_column('PhysiologicalFileID', ForeignKey('physiological_file.PhysiologicalFileID'))
    insert_time    : Mapped[datetime] = mapped_column('InsertTime', default=datetime.now)
    blake2b_hash   : Mapped[str]      = mapped_column('Blake2bHash')
    path           : Mapped[Path]     = mapped_column('FilePath', StringPath)

    physio_file: Mapped['db_physio_file.DbPhysioFile'] = relationship('DbPhysioFile')
