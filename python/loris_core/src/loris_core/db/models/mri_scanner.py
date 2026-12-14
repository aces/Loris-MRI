from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.candidate as db_candidate
from loris_core.db.base import Base


class DbMriScanner(Base):
    __tablename__ = 'mri_scanner'

    id               : Mapped[int]        = mapped_column('ID', primary_key=True)
    manufacturer     : Mapped[str | None] = mapped_column('Manufacturer')
    model            : Mapped[str | None] = mapped_column('Model')
    serial_number    : Mapped[str | None] = mapped_column('Serial_number')
    software_version : Mapped[str | None] = mapped_column('Software')
    candidate_id     : Mapped[int | None] = mapped_column('CandidateID', ForeignKey('candidate.ID'))

    candidate : Mapped['db_candidate.DbCandidate'] = relationship('DbCandidate')
