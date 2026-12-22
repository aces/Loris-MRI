from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session as Database

from lib.db.misc import equals_or_null
from lib.db.models.mri_protocol_group import DbMriProtocolGroup
from lib.db.models.mri_protocol_group_target import DbMriProtocolGroupTarget


def get_mri_protocol_groups_with_session_info(
    db: Database,
    project_id: int | None,
    cohort_id: int | None,
    visit_label: str | None,
) -> Sequence[DbMriProtocolGroup]:
    """
    Get protocol groups targeted to the session project, cohort, and visit.
    """

    return db.execute(select(DbMriProtocolGroup)
        .join(DbMriProtocolGroup.targets)
        .where(
            equals_or_null(DbMriProtocolGroupTarget.project_id, project_id),
            equals_or_null(DbMriProtocolGroupTarget.cohort_id, cohort_id),
            equals_or_null(DbMriProtocolGroupTarget.visit_label, visit_label),
        )
    ).scalars().unique().all()


def try_get_mri_protocol_group_with_id(db: Database, id: int) -> DbMriProtocolGroup | None:
    """
    Get an MRI protocol group from the database using its ID, or return `None` if no protocol
    group is found.
    """

    return db.execute(select(DbMriProtocolGroup)
        .where(DbMriProtocolGroup.id == id)
    ).scalar_one_or_none()
