from datetime import datetime
from pathlib import Path

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.candidate as db_candidate
import loris_core.db.models.dicom_archive as db_dicom_archive
import loris_core.db.models.mri_protocol_group as db_mri_protocol_group
from loris_core.db.base import Base
from loris_core.db.decorators.string_path import StringPath


class DbMriScanProtocolIdentificationError(Base):
    __tablename__ = 'mri_protocol_violated_scans'

    id                       : Mapped[int]             = mapped_column('ID', primary_key=True)
    candidate_id             : Mapped[int | None]      = mapped_column('CandidateID', ForeignKey('candidate.ID'))
    pscid                    : Mapped[str | None]      = mapped_column('PSCID')
    dicom_archive_id         : Mapped[int | None]      = mapped_column('TarchiveID', ForeignKey('tarchive.TarchiveID'))
    time_run                 : Mapped[datetime | None] = mapped_column('time_run')
    series_description       : Mapped[str | None]      = mapped_column('series_description')
    file_path                : Mapped[Path | None]     = mapped_column('minc_location', StringPath)
    patient_name             : Mapped[str | None]      = mapped_column('PatientName')
    tr_range                 : Mapped[str | None]      = mapped_column('TR_range')
    te_range                 : Mapped[str | None]      = mapped_column('TE_range')
    ti_range                 : Mapped[str | None]      = mapped_column('TI_range')
    slice_thickness_range    : Mapped[str | None]      = mapped_column('slice_thickness_range')
    xspace_range             : Mapped[str | None]      = mapped_column('xspace_range')
    yspace_range             : Mapped[str | None]      = mapped_column('yspace_range')
    zspace_range             : Mapped[str | None]      = mapped_column('zspace_range')
    xstep_range              : Mapped[str | None]      = mapped_column('xstep_range')
    ystep_range              : Mapped[str | None]      = mapped_column('ystep_range')
    zstep_range              : Mapped[str | None]      = mapped_column('zstep_range')
    time_range               : Mapped[str | None]      = mapped_column('time_range')
    series_uid               : Mapped[str | None]      = mapped_column('SeriesUID')
    image_type               : Mapped[str | None]      = mapped_column('image_type')
    phase_encoding_direction : Mapped[str | None]      = mapped_column('PhaseEncodingDirection')
    echo_number              : Mapped[str | None]      = mapped_column('EchoNumber')
    protocol_group_id        : Mapped[int | None]      \
        = mapped_column('MriProtocolGroupID', ForeignKey('mri_protocol_group.MriProtocolGroupID'))

    candidate      : Mapped['db_candidate.DbCandidate | None'] \
        = relationship('DbCandidate', back_populates='mri_scan_protocol_identification_errors')
    dicom_archive  : Mapped['db_dicom_archive.DbDicomArchive | None'] \
        = relationship('DbDicomArchive', back_populates='mri_scan_protocol_identification_errors')
    protocol_group : Mapped['db_mri_protocol_group.DbMriProtocolGroup'] \
        = relationship('DbMriProtocolGroup', back_populates='scan_protocol_identification_errors')
