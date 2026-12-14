#!/usr/bin/env python3

"""Script that handles deletion of EEG files"""

import os

from loris_core.database import Database
from loris_core.database_lib.config import Config
from loris_core.lorisgetopt import LorisGetOpt
from loris_core.physio_deletion import delete_physiological_file, validate_file_id


def main():
    usage = (
        "\n"

        "********************************************************************\n"
        " DELETE PHYSIOLOGICAL FILE \n"
        "********************************************************************\n"
        "This script deletes all the data associated with an EEG file"

        "usage  : delete_physiological_file.py -f file_id -p <profile> ...\n\n"

        "options: \n"
        "\t-p, --profile      : Name of the python database config file in config\n"
        "\t-f, --fileid       : Id of the file (PhysiologicalFileID) to delete\n"
        "\t-c, --confirm      : After a trial run, perform the deletion\n"
        "\t-d, --deleteondisk : Delete files on disk\n"
        "\t-v, --verbose      : If set, be verbose\n\n"

        "required options are: \n"
        "\t--fileid\n"
    )

    options_dict = {
        "profile": {
            "value": None, "required": False, "expect_arg": True, "short_opt": "p", "is_path": False
        },
        "fileid": {
            "value": None, "required": True, "expect_arg": True, "short_opt": "f", "is_path": False
        },
        "confirm": {
            "value": None, "required": False, "expect_arg": False, "short_opt": "c", "is_path": False
        },
        "deleteondisk": {
            "value": None, "required": False, "expect_arg": False, "short_opt": "d", "is_path": False
        },
        "verbose": {
            "value": False, "required": False, "expect_arg": False, "short_opt": "v", "is_path": False
        },
        "help": {
            "value": False, "required": False, "expect_arg": False, "short_opt": "h", "is_path": False
        },
    }

    # ---------------------------------------------------------------------------------------------
    # Get the options provided by the user
    # ---------------------------------------------------------------------------------------------
    loris_getopt_obj = LorisGetOpt(usage, options_dict, os.path.basename(__file__[:-3]))
    file_id = loris_getopt_obj.options_dict['fileid']['value']
    confirm = loris_getopt_obj.options_dict['confirm']['value']
    deleteondisk = loris_getopt_obj.options_dict['deleteondisk']['value']
    verbose = loris_getopt_obj.options_dict['verbose']['value']

    # ---------------------------------------------------------------------------------------------
    # Establish database connection
    # ---------------------------------------------------------------------------------------------
    db = Database(loris_getopt_obj.config_info.mysql, verbose)
    db.connect()

    # ---------------------------------------------------------------------------------------------
    # Load the configs
    # ---------------------------------------------------------------------------------------------
    config_db_obj = Config(db, verbose)
    data_path = config_db_obj.get_config("dataDirBasepath")

    # ---------------------------------------------------------------------------------------------
    # Run the script
    # ---------------------------------------------------------------------------------------------
    validate_file_id(db, file_id)
    delete_physiological_file(db, data_path, file_id, confirm, deleteondisk)


if __name__ == "__main__":
    main()
