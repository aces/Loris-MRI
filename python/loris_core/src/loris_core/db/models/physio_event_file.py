from datetime import datetime
from pathlib import Path

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.bids_file as db_bids_file
import loris_core.db.models.imaging_file_type as db_imaging_file_type
import loris_core.db.models.physio_event_parameter as db_physio_event_parameter
import loris_core.db.models.physio_file as db_physio_file
import loris_core.db.models.physio_task_event as db_physio_task_event
import loris_core.db.models.project as db_project
from loris_core.db.base import Base
from loris_core.db.decorators.string_path import StringPath


class DbPhysioEventFile(Base):
    __tablename__ = 'physiological_event_file'

    id             : Mapped[int]         = mapped_column('EventFileID', primary_key=True)
    physio_file_id : Mapped[int | None]  = mapped_column('PhysiologicalFileID', ForeignKey('physiological_file.PhysiologicalFileID'))
    project_id     : Mapped[int | None]  = mapped_column('ProjectID', ForeignKey('Project.ProjectID'))
    file_type      : Mapped[str]         = mapped_column('FileType', ForeignKey('ImagingFileTypes.type'))
    file_path      : Mapped[Path | None] = mapped_column('FilePath', StringPath)
    last_update    : Mapped[datetime]    = mapped_column('LastUpdate', default=datetime.now)
    last_written   : Mapped[datetime]    = mapped_column('LastWritten', default=datetime.now)

    bids_info_id: Mapped[int | None] = mapped_column('BidsInfoID', ForeignKey('bids_file.ID', ondelete='SET NULL'))
    """
    The ID of the BIDS information of this event file, if any.
    """

    physio_file       : Mapped['db_physio_file.DbPhysioFile | None']                     = relationship('DbPhysioFile')
    project           : Mapped['db_project.DbProject | None']                            = relationship('DbProject')
    imaging_file_type : Mapped['db_imaging_file_type.DbImagingFileType | None']          = relationship('DbImagingFileType')
    task_events       : Mapped[list['db_physio_task_event.DbPhysioTaskEvent']]           = relationship('DbPhysioTaskEvent', back_populates='event_file')
    event_parameters  : Mapped[list['db_physio_event_parameter.DbPhysioEventParameter']] = relationship('DbPhysioEventParameter', back_populates='event_file')

    bids_info: Mapped['db_bids_file.DbBidsFile | None'] = relationship('DbBidsFile')
    """
    The BIDS information of this event file, if any.
    """
