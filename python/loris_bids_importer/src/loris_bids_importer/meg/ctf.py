from loris_bids_utils.info import BidsAcquisitionInfo
from loris_bids_utils.meg.ctf.acquisition import MegCtfAcquisition
from loris_bids_utils.meg.ctf.copy_ds import copy_bids_meg_ctf_ds
from loris_bids_utils.meg.ctf.head_shape import MegCtfHeadShapeFile
from loris_bids_utils.meg.reader import BidsMegDataTypeReader
from loris_core.config import get_ephys_visualization_enabled_config
from loris_core.db.models.meg_ctf_head_shape_file import DbMegCtfHeadShapeFile
from loris_core.db.models.session import DbSession
from loris_core.db.queries.hed_schema_node import get_all_hed_schema_nodes
from loris_core.db.queries.meg_ctf_head_shape import try_get_meg_ctf_head_shape_file_with_path
from loris_core.db.queries.physio_file import try_get_physio_file_with_path
from loris_core.env import Env
from loris_core.logging import log, log_warning
from loris_core.physio.chunking import create_physio_channels_chunks
from loris_core.physio.ctf.head_shape import insert_meg_ctf_head_shape_file
from loris_core.physio.events import EventDictFileSource
from loris_core.physio.file import insert_physio_file
from loris_core.physio.parameters import register_physio_file_parameter
from loris_utils.error import group_errors_tuple

from loris_bids_importer.acquisitions import BidsImportFileResult, BidsImportFileStatus, import_bids_acquisitions
from loris_bids_importer.channels import insert_bids_channels_file
from loris_bids_importer.copy_files import copy_loris_bids_file, get_loris_bids_file_path
from loris_bids_importer.dataset import get_or_create_loris_bids_file
from loris_bids_importer.events import insert_bids_event_dict_file, insert_bids_events_file
from loris_bids_importer.file_type import get_check_bids_imaging_file_type
from loris_bids_importer.importer import BidsImporter
from loris_bids_importer.physio import (
    get_check_bids_physio_file_hash,
    get_check_bids_physio_modality,
    get_check_bids_physio_output_type,
)


def import_bids_meg_ctf_data_type(
    env: Env,
    importer: BidsImporter,
    session: DbSession,
    data_type: BidsMegDataTypeReader,
):
    """
    Import a BIDS MEG CTF data type directory into LORIS.
    """

    if data_type.head_shape_file is not None:
        head_shape_file = import_bids_meg_ctf_head_shape_file(
            env,
            importer,
            session,
            data_type.name,
            data_type.head_shape_file,
       )
    else:
        head_shape_file = None

    import_bids_acquisitions(
        env,
        importer,
        session,
        data_type.acquisitions,
        lambda acquisition, bids_info: import_bids_meg_ctf_acquisition(
            env,
            importer,
            session,
            acquisition,
            bids_info,
            head_shape_file,
        ),
    )


def import_bids_meg_ctf_head_shape_file(
    env: Env,
    importer: BidsImporter,
    session: DbSession,
    data_type: str,
    head_shape_file: MegCtfHeadShapeFile,
) -> DbMegCtfHeadShapeFile:
    """
    Import the CTF head shape file shared by the acquisitions of a BIDS MEG data type.
    """

    loris_file_path = get_loris_bids_file_path(
        importer,
        session,
        data_type,
        head_shape_file.path,
    )

    db_head_shape_file = try_get_meg_ctf_head_shape_file_with_path(env.db, loris_file_path)
    if db_head_shape_file is not None:
        return db_head_shape_file

    copy_loris_bids_file(importer, head_shape_file.path, loris_file_path)
    bids_file = get_or_create_loris_bids_file(env, importer, head_shape_file.path, loris_file_path)
    return insert_meg_ctf_head_shape_file(env, head_shape_file, loris_file_path, bids_file)


def import_bids_meg_ctf_acquisition(
    env: Env,
    importer: BidsImporter,
    session: DbSession,
    acquisition: MegCtfAcquisition,
    bids_info: BidsAcquisitionInfo,
    head_shape_file: DbMegCtfHeadShapeFile | None,
) -> BidsImportFileResult:
    """
    Import a BIDS MEG CTF acquisition into LORIS.
    """

    loris_file_path = get_loris_bids_file_path(importer, session, bids_info.data_type, acquisition.ctf_path)

    loris_file = try_get_physio_file_with_path(env.db, loris_file_path)
    if loris_file is not None:
        return BidsImportFileResult(BidsImportFileStatus.IGNORE, loris_file_path)

    modality, output_type, file_type, file_hash = group_errors_tuple(
        f"Error while checking database information for MEG acquisition '{bids_info.name}'.",
        lambda: get_check_bids_physio_modality(env, bids_info.data_type),
        lambda: get_check_bids_physio_output_type(env, importer.args.type or 'raw'),
        lambda: get_check_bids_imaging_file_type(env, 'ctf'),
        lambda: get_check_bids_physio_file_hash(env, acquisition.ctf_path),
    )

    check_bids_meg_metadata_files(env, acquisition, bids_info)

    if importer.args.copy:
        copy_bids_meg_ctf_ds(acquisition.ctf_path, importer.data_dir_path / loris_file_path)

    bids_file = get_or_create_loris_bids_file(env, importer, acquisition.ctf_path, loris_file_path)

    physio_file = insert_physio_file(
        env,
        session,
        loris_file_path,
        file_type,
        modality,
        output_type,
        bids_info.scan_row.get_acquisition_time() if bids_info.scan_row is not None else None,
        bids_info=bids_file,
        head_shape_file=head_shape_file,
    )

    register_physio_file_parameter(env, physio_file, 'physiological_file_blake2b_hash', file_hash)

    # Handle the BIDS JSON sidecar.
    loris_sidecar_path = get_loris_bids_file_path(importer, session, bids_info.data_type, acquisition.sidecar_file.path)
    copy_loris_bids_file(importer, acquisition.sidecar_file.path, loris_sidecar_path)
    get_or_create_loris_bids_file(env, importer, acquisition.sidecar_file.path, loris_sidecar_path)

    for name, value in acquisition.sidecar_file.data.items():
        register_physio_file_parameter(env, physio_file, name, value)

    if acquisition.events_file is not None:
        hed_union = get_all_hed_schema_nodes(env.db)

        loris_events_file_path = get_loris_bids_file_path(
            importer, session, bids_info.data_type, acquisition.events_file.path
        )

        copy_loris_bids_file(importer, acquisition.events_file.path, loris_events_file_path)

        insert_bids_events_file(
            env, importer, physio_file, acquisition.events_file, loris_events_file_path, {}, {}, hed_union
        )

        if acquisition.events_file.dictionary is not None:
            loris_event_dict_file_path = get_loris_bids_file_path(
                importer, session, bids_info.data_type, acquisition.events_file.dictionary.path
            )

            copy_loris_bids_file(
                importer,
                acquisition.events_file.dictionary.path,
                loris_event_dict_file_path,
            )

            insert_bids_event_dict_file(
                env,
                importer,
                EventDictFileSource.from_file(physio_file),
                acquisition.events_file.dictionary,
                loris_event_dict_file_path,
            )

    if acquisition.channels_file is not None:
        loris_channels_file_path = get_loris_bids_file_path(
            importer, session, bids_info.data_type, acquisition.channels_file.path
        )

        copy_loris_bids_file(importer, acquisition.channels_file.path, loris_channels_file_path)
        insert_bids_channels_file(env, importer, physio_file, session, bids_info, acquisition.channels_file)

    env.db.commit()

    log(env, f"MEG file successfully imported with ID: {physio_file.id}.")

    if get_ephys_visualization_enabled_config(env):
        log(env, "Creating visualization chunks...")
        create_physio_channels_chunks(env, physio_file)

    env.db.commit()

    return BidsImportFileResult(BidsImportFileStatus.SUCCESS, loris_file_path)


def check_bids_meg_metadata_files(env: Env, acquisition: MegCtfAcquisition, bids_info: BidsAcquisitionInfo):
    """
    Check for the presence of BIDS metadata files for the BIDS MEG acquisition and warn the user if
    that is not the case.
    """

    if acquisition.channels_file is None:
        log_warning(env, f"No channels file found for acquisition '{bids_info.name}'.")

    if acquisition.events_file is None:
        log_warning(env, f"No events file found for acquisition '{bids_info.name}'.")

    if acquisition.events_file is not None and acquisition.events_file.dictionary is not None:
        log_warning(env, f"No events dictionary file found for acquisition '{bids_info.name}'.")
