from typing import Any

import pytest
from loris_dicom_to_bids_converter.scripts.insert_nifti import input_error_checking

from lib import exitcode
from lib.lorisgetopt import LorisGetOpt


@pytest.mark.parametrize('archive_option', ['upload_id', 'tarchive_path', 'force'])
@pytest.mark.parametrize('with_sidecar', [False, True])
@pytest.mark.parametrize('with_scan_type', [False, True])
def test_insert_nifti_argument_requirements(
    archive_option: str, with_sidecar: bool, with_scan_type: bool, capsys: pytest.CaptureFixture[str],
):
    options: Any = LorisGetOpt.__new__(LorisGetOpt)
    options.options_dict = {
        'json_path': {'value': 'image.json' if with_sidecar else None},
        'loris_scan_type': {'value': 'T1w' if with_scan_type else None},
        'upload_id': {'value': 1 if archive_option == 'upload_id' else None},
        'tarchive_path': {'value': 'archive.tar' if archive_option == 'tarchive_path' else None},
        'force': {'value': archive_option == 'force'},
    }
    if with_sidecar or (with_scan_type and archive_option != 'force'):
        input_error_checking(options)
    else:
        with pytest.raises(SystemExit) as error:
            input_error_checking(options)
        assert error.value.code == exitcode.MISSING_ARG
        assert 'json_path' in capsys.readouterr().out
