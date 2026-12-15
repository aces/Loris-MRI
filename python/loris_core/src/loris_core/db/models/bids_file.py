from datetime import datetime
from pathlib import Path

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.bids_dataset as db_bids_dataset
import loris_core.db.models.bids_file_entity as db_bids_file_entity
from loris_core.db.base import Base
from loris_core.db.decorators.int_bool import IntBool
from loris_core.db.decorators.string_path import StringPath


class DbBidsFile(Base):
    """
    A file within a LORIS BIDS dataset.
    """

    __tablename__ = 'bids_file'
    __table_args__ = (
        UniqueConstraint('DatasetID', 'Path', name='bids_file_dataset_id_path_unique'),
    )

    id: Mapped[int] = mapped_column('ID', primary_key=True, autoincrement=True)
    """
    The ID of this BIDS file.
    """

    dataset_id: Mapped[int] = mapped_column('DatasetID', ForeignKey('bids_dataset.ID', ondelete='CASCADE'))
    """
    The ID of the BIDS dataset to which this file belongs.
    """

    path: Mapped[Path] = mapped_column('Path', StringPath)
    """
    The path of this file relative to its LORIS BIDS dataset.
    """

    suffix: Mapped[str | None] = mapped_column('Suffix')
    """
    The BIDS suffix of this file, if any.
    """

    extension: Mapped[str | None] = mapped_column('Extension')
    """
    The file extension, including multiple extensions, without its leading dot, if any.
    """

    source_path: Mapped[Path | None] = mapped_column('SourcePath', StringPath)
    """
    The source path of this file relative to the BIDS dataset from which it was imported.
    """

    insert_time: Mapped[datetime] = mapped_column('InsertTime', default=datetime.now)
    """
    The time at which this BIDS dataset was created in LORIS.
    """

    blake2b_hash: Mapped[str] = mapped_column('Blake2bHash')
    """
    The BLAKE2b hash of this file.
    """

    derivative: Mapped[bool] = mapped_column('Derivative', IntBool)
    """
    Whether this file is a BIDS derivative.
    """

    dataset: Mapped['db_bids_dataset.DbBidsDataset'] = relationship('DbBidsDataset')
    """
    The BIDS dataset to which this file belongs.
    """

    entities: Mapped[list['db_bids_file_entity.DbBidsFileEntity']] = relationship('DbBidsFileEntity', back_populates='file')
    """
    The BIDS entities of this file name.
    """
