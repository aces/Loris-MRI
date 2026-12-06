from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

from lib.imaging_lib.nifti import NiftiSpatialInfo, add_nifti_spatial_file_parameters


@pytest.mark.parametrize('shape', [(4, 5, 6), (4, 5, 6, 7)])
def test_nifti_geometry_and_file_parameters(tmp_path: Path, shape: tuple[int, ...]):
    path = tmp_path / 'image.nii'
    nib.save(nib.Nifti1Image(np.zeros(shape), np.diag([1., 2., 3., 1.])), path)  # type: ignore
    info = NiftiSpatialInfo.from_file(path)
    assert info == NiftiSpatialInfo(4, 5, 6, 1., 2., 3., 7 if len(shape) == 4 else None)
    parameters = {'xspace': 999, 'SeriesDescription': 'T1w'}
    add_nifti_spatial_file_parameters(info, parameters)
    assert parameters == {
        'xspace': 4, 'yspace': 5, 'zspace': 6,
        'xstep': 1., 'ystep': 2., 'zstep': 3.,
        'time': 7 if len(shape) == 4 else None,
        'SeriesDescription': 'T1w',
    }
