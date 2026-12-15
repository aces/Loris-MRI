import getpass
from datetime import datetime
from pathlib import Path

from loris_core.db.models.bids_file import DbBidsFile
from loris_core.db.models.imaging_file_type import DbImagingFileType
from loris_core.db.models.meg_ctf_head_shape_file import DbMegCtfHeadShapeFile
from loris_core.db.models.physio_file import DbPhysioFile
from loris_core.db.models.physio_modality import DbPhysioModality
from loris_core.db.models.physio_output_type import DbPhysioOutputType
from loris_core.db.models.session import DbSession
from loris_core.env import Env


def insert_physio_file(
    env: Env,
    session: DbSession,
    file_path: Path,
    file_type: DbImagingFileType,
    modality: DbPhysioModality,
    output_type: DbPhysioOutputType,
    acquisition_time: datetime | None,
    bids_info: DbBidsFile | None,
    head_shape_file: DbMegCtfHeadShapeFile | None = None,
) -> DbPhysioFile:
    """
    Insert a physiological file into the database.
    """

    file = DbPhysioFile(
        path               = file_path,
        type               = file_type.name,
        session_id         = session.id,
        modality_id        = modality.id,
        output_type_id     = output_type.id,
        acquisition_time   = acquisition_time,
        inserted_by_user   = getpass.getuser(),
        bids_info_id       = bids_info.id if bids_info is not None else None,
        head_shape_file_id = head_shape_file.id if head_shape_file is not None else None,
    )

    env.db.add(file)
    env.db.flush()
    return file
