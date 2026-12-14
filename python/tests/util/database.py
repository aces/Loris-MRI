from loris_core.config_file import load_config
from loris_core.db.connect import get_database_engine
from sqlalchemy.orm import Session


def get_integration_database_engine():
    """
    Get an SQLAlchemy engine for the integration testing database using the configuration from the
    Python configuration file.
    """

    config = load_config('config.py')
    return get_database_engine(config.mysql)


def get_integration_database_session():
    """
    Get an SQLAlchemy session for the integration testing database using the configuration from the
    Python configuration file.
    """

    return Session(get_integration_database_engine())
