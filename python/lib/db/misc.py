from datetime import datetime
from typing import TypeVar

from sqlalchemy import SQLColumnExpression, func, or_, select
from sqlalchemy.orm import Session as Database
from sqlalchemy.sql.elements import ColumnElement


def get_database_time(db: Database) -> datetime:
    """
    Get the current time from the database server.
    """

    return db.execute(select(func.now())).scalar_one()


T = TypeVar('T')


def equals_or_null(column: SQLColumnExpression[T | None], value: T) -> ColumnElement[bool]:
    """
    Return a query predicate that checks whether a column is `NULL` or equal to a value.
    """

    return or_(column == None, column == value)
