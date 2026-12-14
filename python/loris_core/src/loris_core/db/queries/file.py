from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session as Database

from loris_core.db.models.file import DbFile
from loris_core.db.models.file_parameter import DbFileParameter
from loris_core.db.models.parameter_type import DbParameterType


def try_get_file_with_unique_combination(
    db: Database,
    series_uid: str,
    echo_time: float | None,
    echo_number: str | None,
    phase_encoding_direction: str | None
) -> DbFile | None:
    """
    Get a file from the database using its series UID, echo time, echo number and phase encoding
    direction, or return `None` if no file is found.
    """

    return db.execute(select(DbFile)
        .where(DbFile.series_uid == series_uid)
        .where(DbFile.echo_time == echo_time)
        .where(DbFile.echo_number == echo_number)
        .where(DbFile.phase_encoding_direction == phase_encoding_direction)
    ).scalar_one_or_none()


def try_get_file_with_id(db: Database, id: int) -> DbFile | None:
    """
    Get an imaging file from the database using its ID, or return `None` if no imaging file is
    found.
    """

    return db.execute(select(DbFile)
        .where(DbFile.id == id)
    ).scalar_one_or_none()


def try_get_file_with_path(db: Database, path: Path) -> DbFile | None:
    """
    Get an imaging file from the database using its path, or return `None` if no imaging file is
    found.
    """

    return db.execute(select(DbFile)
        .where(DbFile.path == path)
    ).scalar_one_or_none()


def try_get_file_with_hash(db: Database, file_hash: str) -> DbFile | None:
    """
    Get an imaging file from the database using its BLAKE2b or MD5 hash, or return `None` if no
    imaging file is found.
    """

    return db.execute(select(DbFile)
        .join(DbFile.parameters)
        .join(DbFileParameter.type)
        .where(DbParameterType.name.in_(['file_blake2b_hash', 'md5hash']))
        .where(DbFileParameter.value == file_hash)
    ).scalar_one_or_none()


def delete_file(db: Database, file_id: int):
    """
    Delete from the database a file entry based on a file ID.
    """

    db.execute(delete(DbFile)
       .where(DbFile.id == file_id))
