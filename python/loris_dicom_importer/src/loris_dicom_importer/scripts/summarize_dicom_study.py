#!/usr/bin/env python

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import loris_core.exitcode
from loris_utils.cli import cli_path_argument

from loris_dicom_importer.summary_get import get_dicom_study_summary
from loris_dicom_importer.summary_write import write_dicom_study_summary

parser = argparse.ArgumentParser(description=(
        'Read a DICOM directory and print the DICOM summary of this directory '
        'in the the console.'
    ))

parser.add_argument(
    'directory',
    type=cli_path_argument(resolve=True, exists=True, readable=True, is_dir=True),
    help='The DICOM directory')

parser.add_argument(
    '--verbose',
    action='store_true',
    help='Set the script to be verbose')


@dataclass
class Args:
    directory: Path
    verbose: bool


def main() -> None:
    parsed_args = parser.parse_args()
    args = Args(parsed_args.directory, parsed_args.verbose)

    try:
        summary = get_dicom_study_summary(args.directory, args.verbose)
    except Exception as e:
        print(
            (
                f"ERROR: Cannot create a summary for the directory '{args.directory}'.\n"
                f"Exception message:\n{e}"
            ),
            file=sys.stderr
        )
        exit(loris_core.exitcode.INVALID_DICOM)

    print(write_dicom_study_summary(summary))


if __name__ == "__main__":
    main()
