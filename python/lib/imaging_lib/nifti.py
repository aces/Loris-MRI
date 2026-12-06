from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import nibabel as nib


@dataclass(frozen=True)
class NiftiSpatialInfo:
    """
    Image dimensions and voxel sizes read from a NIfTI header.
    """

    xspace: int
    yspace: int
    zspace: int
    xstep: float
    ystep: float
    zstep: float
    time: int | None

    @staticmethod
    def from_file(path: Path) -> 'NiftiSpatialInfo':
        img = nib.load(path)  # type: ignore

        zooms = cast(tuple[float, ...], img.header.get_zooms())  # type: ignore
        shape = cast(tuple[int, ...], img.shape)  # type: ignore

        return NiftiSpatialInfo(
            xspace=shape[0], yspace=shape[1], zspace=shape[2],
            xstep=zooms[0], ystep=zooms[1], zstep=zooms[2],
            time=shape[3] if len(shape) == 4 else None,
        )


def add_nifti_spatial_file_parameters(spatial_info: NiftiSpatialInfo, file_parameters: dict[str, Any]):
    """
    Add the NIfTI spatial properties to the LORIS parameter dictionary.
    """

    file_parameters.update({
        'xspace': spatial_info.xspace,
        'yspace': spatial_info.yspace,
        'zspace': spatial_info.zspace,
        'xstep': spatial_info.xstep,
        'ystep': spatial_info.ystep,
        'zstep': spatial_info.zstep,
        'time': spatial_info.time,
    })
