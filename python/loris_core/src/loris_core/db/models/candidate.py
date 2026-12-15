from datetime import date, datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.cohort as db_cohort
import loris_core.db.models.mri_scan_protocol_identification_error as db_mri_scan_protocol_identification_error
import loris_core.db.models.mri_scan_protocol_validation_error as db_mri_scan_protocol_validation_error
import loris_core.db.models.project as db_project
import loris_core.db.models.session as db_session
import loris_core.db.models.site as db_site
from loris_core.db.base import Base
from loris_core.db.decorators.true_false_bool import TrueFalseBool
from loris_core.db.decorators.y_n_bool import YNBool


class DbCandidate(Base):
    __tablename__ = 'candidate'

    id                      : Mapped[int]         = mapped_column('ID', primary_key=True)
    cand_id                 : Mapped[int]         = mapped_column('CandID')
    psc_id                  : Mapped[str]         = mapped_column('PSCID', default='')
    external_id             : Mapped[str | None]  = mapped_column('ExternalID')
    date_of_birth           : Mapped[date | None] = mapped_column('DoB')
    date_of_death           : Mapped[date | None] = mapped_column('DoD')
    date_of_death_precision : Mapped[str | None]  = mapped_column('DoD_precision')
    edc                     : Mapped[date | None] = mapped_column('EDC')
    sex                     : Mapped[str | None]  = mapped_column('Sex')
    registration_site_id    : Mapped[int]         = mapped_column('RegistrationCenterID', ForeignKey('psc.CenterID'))
    registration_project_id : Mapped[int]         = mapped_column('RegistrationProjectID', ForeignKey('Project.ProjectID'))
    registration_cohort_id  : Mapped[int | None]  = mapped_column('RegistrationCohortID', ForeignKey('cohort.CohortID'))
    ethnicity               : Mapped[str | None]  = mapped_column('Ethnicity')
    active                  : Mapped[bool]        = mapped_column('Active', YNBool, default=True)
    date_active             : Mapped[date | None] = mapped_column('Date_active')
    registered_by           : Mapped[str | None]  = mapped_column('RegisteredBy')
    user_id                 : Mapped[str]         = mapped_column('UserID', default='')
    date_registered         : Mapped[date | None] = mapped_column('Date_registered')
    flagged_caveatemptor    : Mapped[bool | None] = mapped_column('flagged_caveatemptor', TrueFalseBool, default=False)
    flagged_reason          : Mapped[int | None]  = mapped_column('flagged_reason')
    flagged_other           : Mapped[str | None]  = mapped_column('flagged_other')
    flagged_other_status    : Mapped[str | None]  = mapped_column('flagged_other_status')
    test_date               : Mapped[datetime]    = mapped_column('Testdate', default=datetime.now)
    entity_type             : Mapped[str]         = mapped_column('Entity_type', default='Human')
    proband_sex             : Mapped[str | None]  = mapped_column('ProbandSex')
    proband_sate_of_birth   : Mapped[date | None] = mapped_column('ProbandDoB')

    sessions             : Mapped[list['db_session.DbSession']] = relationship('DbSession', back_populates='candidate')
    registration_site    : Mapped['db_site.DbSite']             = relationship('DbSite')
    registration_project : Mapped['db_project.DbProject']       = relationship('DbProject')
    registration_cohort  : Mapped['db_cohort.DbCohort | None']  = relationship('DbCohort')
    mri_scan_protocol_identification_errors: Mapped[list['db_mri_scan_protocol_identification_error.DbMriScanProtocolIdentificationError']] \
        = relationship('DbMriScanProtocolIdentificationError', back_populates='candidate')
    mri_scan_protocol_validation_errors: Mapped[list['db_mri_scan_protocol_validation_error.DbMriScanProtocolValidationError']] \
        = relationship('DbMriScanProtocolValidationError', back_populates='candidate')
