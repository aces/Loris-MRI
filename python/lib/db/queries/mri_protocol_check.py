from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session as Database

from lib.db.misc import equals_or_null
from lib.db.models.mri_protocol_check import DbMriProtocolCheck
from lib.db.models.mri_protocol_check_group import DbMriProtocolCheckGroup
from lib.db.models.mri_protocol_check_group_target import DbMriProtocolCheckGroupTarget


def get_mri_protocol_checks_with_scan_info(
    db: Database,
    project_id: int | None,
    cohort_id: int | None,
    visit_label: str | None,
    scan_type_id: int,
) -> Sequence[DbMriProtocolCheck]:
    """
    Get the MRI protocol checks applicable to a scan from the database using that scan session and
    scanner information.
    """

    return db.execute(select(DbMriProtocolCheck)
        .join(DbMriProtocolCheck.group)
        .join(DbMriProtocolCheckGroup.targets)
        .where(
            DbMriProtocolCheck.scan_type_id == scan_type_id,
            equals_or_null(DbMriProtocolCheckGroupTarget.project_id, project_id),
            equals_or_null(DbMriProtocolCheckGroupTarget.cohort_id, cohort_id),
            equals_or_null(DbMriProtocolCheckGroupTarget.visit_label, visit_label),
        )
    ).scalars().unique().all()
