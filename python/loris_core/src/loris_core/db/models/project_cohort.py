from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.project as db_project
from loris_core.db.base import Base


class DbProjectCohort(Base):
    __tablename__ = 'project_cohort_rel'

    id         : Mapped[int] = mapped_column('ProjectCohortRelID', primary_key=True)
    project_id : Mapped[int] = mapped_column('ProjectID', ForeignKey('Project.ProjectID'))
    cohort_id  : Mapped[int] = mapped_column('CohortID')

    project : Mapped['db_project.DbProject'] = relationship('DbProject')
