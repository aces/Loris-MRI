import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from loris_bids_utils.mri.sidecar import BidsMriSidecarJsonFile

from lib.imaging_lib.nifti import NiftiSpatialInfo

pytest_plugins = ['tests.fixtures']


@pytest.fixture
def make_mri_sidecar(tmp_path: Path) -> Callable[[dict[str, Any]], BidsMriSidecarJsonFile]:
    def make(data: dict[str, Any]) -> BidsMriSidecarJsonFile:
        path = tmp_path / 'image.json'
        path.write_text(json.dumps(data))
        return BidsMriSidecarJsonFile(path)

    return make


@pytest.fixture
def spatial_info() -> NiftiSpatialInfo:
    return NiftiSpatialInfo(xspace=128, yspace=128, zspace=64, xstep=1, ystep=1, zstep=2, time=None)
