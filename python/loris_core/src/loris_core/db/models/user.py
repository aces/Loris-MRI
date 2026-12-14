from datetime import date

from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.permission as db_permission
import loris_core.db.models.project as db_project
import loris_core.db.models.site as db_site
import loris_core.db.models.user_permission  # type: ignore  # ruff:ignore[unused-import]
import loris_core.db.models.user_project  # type: ignore  # ruff:ignore[unused-import]
import loris_core.db.models.user_site  # type: ignore  # ruff:ignore[unused-import]
from loris_core.db.base import Base
from loris_core.db.decorators.int_bool import IntBool
from loris_core.db.decorators.y_n_bool import YNBool


class DbUser(Base):
    __tablename__ = 'users'

    id                       : Mapped[int]          = mapped_column('ID', primary_key=True)
    username                 : Mapped[str]          = mapped_column('UserID', default='')
    password                 : Mapped[str | None]   = mapped_column('Password')
    real_name                : Mapped[str | None]   = mapped_column('Real_name')
    first_name               : Mapped[str | None]   = mapped_column('First_name')
    last_name                : Mapped[str | None]   = mapped_column('Last_name')
    degree                   : Mapped[str | None]   = mapped_column('Degree')
    position_title           : Mapped[str | None]   = mapped_column('Position_title')
    institution              : Mapped[str | None]   = mapped_column('Institution')
    department               : Mapped[str | None]   = mapped_column('Department')
    address                  : Mapped[str | None]   = mapped_column('Address')
    city                     : Mapped[str | None]   = mapped_column('City')
    state                    : Mapped[str | None]   = mapped_column('State')
    zip_code                 : Mapped[str | None]   = mapped_column('Zip_code')
    country                  : Mapped[str | None]   = mapped_column('Country')
    phone                    : Mapped[str | None]   = mapped_column('Phone')
    fax                      : Mapped[str | None]   = mapped_column('Fax')
    email                    : Mapped[str]          = mapped_column('Email', default='')
    privilege                : Mapped[bool]         = mapped_column('Privilege', IntBool, default=False)
    pscpi                    : Mapped[bool]         = mapped_column('PSCPI', YNBool, default=False)
    db_access                : Mapped[str]          = mapped_column('DBAccess', default='')
    active                   : Mapped[bool]         = mapped_column('Active', YNBool, default=True)
    password_hash            : Mapped[str | None]   = mapped_column('Password_hash')
    password_change_required : Mapped[bool]         = mapped_column('PasswordChangeRequired', IntBool, default=False)
    totp_secret              : Mapped[bytes | None] = mapped_column('TOTPSecret')
    pending_approval         : Mapped[bool | None]  = mapped_column('Pending_approval', YNBool, default=True)
    doc_repo_notifications   : Mapped[bool | None]  = mapped_column('Doc_Repo_Notifications', YNBool, default=False)
    language_preference      : Mapped[int | None]   = mapped_column('language_preference')
    active_from              : Mapped[date | None]  = mapped_column('active_from')
    active_to                : Mapped[date | None]  = mapped_column('active_to')
    account_request_date     : Mapped[date | None]  = mapped_column('account_request_date')

    projects: Mapped[list['db_project.DbProject']] = relationship('DbProject', secondary='user_project_rel')
    """
    The projects to which this user belongs to.
    """

    sites: Mapped[list['db_site.DbSite']] = relationship('DbSite', secondary='user_psc_rel')
    """
    The sites to which this user belongs to.
    """

    permissions: Mapped[list['db_permission.DbPermission']] = relationship('DbPermission', secondary='user_perm_rel')
    """
    The permissions granted to this user.
    """
