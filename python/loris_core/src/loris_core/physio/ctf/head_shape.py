from decimal import Decimal
from pathlib import Path

from loris_bids_utils.meg.ctf.head_shape import MegCtfHeadShapeFile
from loris_utils.crypto import compute_file_blake2b_hash

from loris_core.db.models.bids_file import DbBidsFile
from loris_core.db.models.meg_ctf_head_shape_file import DbMegCtfHeadShapeFile
from loris_core.db.models.meg_ctf_head_shape_point import DbMegCtfHeadShapePoint
from loris_core.env import Env


def insert_meg_ctf_head_shape_file(
    env: Env,
    head_shape_file: MegCtfHeadShapeFile,
    loris_head_shape_file_path: Path,
    bids_info: DbBidsFile,
) -> DbMegCtfHeadShapeFile:
    """
    Insert a MEG CTF head shape file into the LORIS database.
    """

    blake2b_hash = compute_file_blake2b_hash(head_shape_file.path)

    db_head_shape_file = DbMegCtfHeadShapeFile(
        path         = loris_head_shape_file_path,
        blake2b_hash = blake2b_hash,
        bids_info_id = bids_info.id,
    )

    env.db.add(db_head_shape_file)
    env.db.flush()

    for point in head_shape_file.points:
        env.db.add(DbMegCtfHeadShapePoint(
            file_id = db_head_shape_file.id,
            name    = point.label,
            x       = Decimal(point.x),
            y       = Decimal(point.y),
            z       = Decimal(point.z),
        ))

    env.db.flush()
    return db_head_shape_file
