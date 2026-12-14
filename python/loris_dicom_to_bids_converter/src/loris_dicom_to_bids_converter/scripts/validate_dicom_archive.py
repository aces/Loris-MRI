#!/usr/bin/env python

"""Validate a DICOM archive from the filesystem against its database record."""

import argparse
from pathlib import Path

from loris_core.config_file import load_config
from loris_core.make_env import make_env
from loris_utils.cli import cli_int_argument, cli_path_argument

from loris_dicom_to_bids_converter.dicom_archive_validation import validate_dicom_archive


def main():
    parser = argparse.ArgumentParser(
        description="Validate a DICOM archive and update its MRI upload record.",
    )

    parser.add_argument('-p', '--profile',
        help="Name of the Python database config file in the config directory.")

    parser.add_argument('-t', '--dicom-archive-path',
        type=cli_path_argument(resolve=True, exists=True, readable=True, is_file=True),
        required=True,
        help="Absolute path to the DICOM archive to validate.")

    parser.add_argument('-u', '--upload-id',
        type=cli_int_argument(min=1),
        required=True,
        help="ID of the MRI upload associated with the DICOM archive.")

    parser.add_argument('-v', '--verbose',
        action="store_true",
        help="Print verbose progress information.")

    args = parser.parse_args()

    profile: str | None = args.profile
    dicom_archive_path: Path = args.dicom_archive_path
    upload_id: int = args.upload_id
    verbose: bool = args.verbose

    config = load_config(profile)
    env = make_env('validate-dicom-archive', args, config, verbose)

    validate_dicom_archive(env, dicom_archive_path, upload_id)


if __name__ == '__main__':
    main()
