from datetime import date, datetime
from pathlib import Path

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

import loris_core.db.models.bids_file as db_bids_file
import loris_core.db.models.dicom_archive as db_dicom_archive
import loris_core.db.models.file_parameter as db_file_parameter
import loris_core.db.models.session as db_session
from loris_core.db.base import Base
from loris_core.db.decorators.int_bool import IntBool
from loris_core.db.decorators.int_datetime import IntDatetime
from loris_core.db.decorators.string_path import StringPath


class DbFile(Base):
    __tablename__ = 'files'

    id                             : Mapped[int]          = mapped_column('FileID', primary_key=True)
    session_id                     : Mapped[int]          = mapped_column('SessionID', ForeignKey('session.ID'))
    path                           : Mapped[Path]         = mapped_column('File', StringPath, default='')
    series_uid                     : Mapped[str | None]   = mapped_column('SeriesUID')
    echo_time                      : Mapped[float | None] = mapped_column('EchoTime')
    phase_encoding_direction       : Mapped[str | None]   = mapped_column('PhaseEncodingDirection')
    echo_number                    : Mapped[str | None]   = mapped_column('EchoNumber')
    coordinate_space               : Mapped[str | None]   = mapped_column('CoordinateSpace')
    output_type                    : Mapped[str]          = mapped_column('OutputType', default='')
    scan_type_id                   : Mapped[int | None]   = mapped_column('MriScanTypeID')
    file_type                      : Mapped[str | None]   = mapped_column('FileType')
    inserted_by_user_id            : Mapped[str]          = mapped_column('InsertedByUserID', default='')
    insert_time                    : Mapped[datetime]     = mapped_column('InsertTime', IntDatetime, default=datetime.fromtimestamp(0))
    source_pipeline                : Mapped[str | None]   = mapped_column('SourcePipeline')
    pipeline_date                  : Mapped[date | None]  = mapped_column('PipelineDate')
    source_file_id                 : Mapped[int | None]   = mapped_column('SourceFileID')
    process_protocol_id            : Mapped[int | None]   = mapped_column('ProcessProtocolID')
    caveat                         : Mapped[bool | None]  = mapped_column('Caveat', IntBool)
    dicom_archive_id               : Mapped[int | None]   = mapped_column('TarchiveSource', ForeignKey('tarchive.TarchiveID'))
    hrrt_archive_id                : Mapped[int | None]   = mapped_column('HrrtArchiveID')
    scanner_id                     : Mapped[int | None]   = mapped_column('ScannerID')
    acquisition_order_per_modality : Mapped[int | None]   = mapped_column('AcqOrderPerModality')
    acquisition_date               : Mapped[date | None]  = mapped_column('AcquisitionDate')

    bids_info_id: Mapped[int | None] = mapped_column('BidsInfoID', ForeignKey('bids_file.ID', ondelete='SET NULL'))
    """
    The ID of the BIDS information of this file, if any.
    """

    bids_info: Mapped['db_bids_file.DbBidsFile | None'] = relationship('DbBidsFile')
    """
    The BIDS information of this file, if any.
    """

    session: Mapped['db_session.DbSession'] = relationship('DbSession', back_populates='files')
    """
    The session to which this file belongs.
    """

    parameters: Mapped[list['db_file_parameter.DbFileParameter']] = relationship('DbFileParameter', back_populates='file')
    """
    The parameters attached to this file.
    """

    dicom_archive: Mapped['db_dicom_archive.DbDicomArchive | None'] = relationship('DbDicomArchive', back_populates='mri_files')
    """
    The source DICOM archive from which this file was generated.
    """
