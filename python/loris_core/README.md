# LORIS core

The LORIS core package, a library to interact with a LORIS instance, including the database, configuration, permissions, core imaging pipelines...

## Installation

The LORIS core package is installed by default with LORIS Python.

To help legacy instances to update, its library modules and scripts are also available through the `$PYTHONPATH` and `$PATH` environment variables on default LORIS-MRI installations.

## Commands

This package installs the following commands in the Python environment:

- `check-orm-sql-sync`: Compare ORM models with the configured SQL database.
- `create-nifti-pic`: Create preview pictures for registered NIfTI files.
- `create-ephys-chunks`: Create chunks for registered electrophysiology files.
