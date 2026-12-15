import subprocess

from loris_utils.path import get_path_stem

import loris_core.exitcode
from loris_core.config import get_data_dir_path_config, get_ephys_chunks_dir_path_config
from loris_core.db.models.physio_file import DbPhysioFile
from loris_core.env import Env
from loris_core.logging import log, log_error_exit
from loris_core.physio.parameters import register_physio_file_parameter


def create_physio_channels_chunks(env: Env, physio_file: DbPhysioFile):
    """
    Create the channels chunks for a physiological file based on its source MEG CTF directory.
    """

    match physio_file.type:
        case 'ctf':
            script = 'ctf-to-chunks'
        case 'edf':
            script = 'edf-to-chunks'
        case 'set':
            script = 'eeglab-to-chunks'
        case _:
            log_error_exit(
                env,
                f"Chunking not supported for physiological file type '{physio_file.type}'.",
                loris_core.exitcode.CHUNK_CREATION_FAILURE,
            )

    data_dir_path = get_data_dir_path_config(env)
    file_path = data_dir_path / physio_file.path

    chunk_root_dir_path = get_dataset_chunks_dir_path(env, physio_file)
    chunk_path = chunk_root_dir_path / f'{get_path_stem(physio_file.path)}.chunks'

    command_parts = [script, str(file_path), '--destination', str(chunk_root_dir_path)]

    try:
        log(env, f"Running chunking script with command: {' '.join(command_parts)}")
        subprocess.run(
            command_parts,
            stdout=subprocess.DEVNULL if not env.verbose else None,
            stderr=subprocess.PIPE,
            check=True,
        )
    except OSError:
        log_error_exit(
            env,
            "Electrophysiology chunker script not found.",
            loris_core.exitcode.CHUNK_CREATION_FAILURE,
        )
    except subprocess.CalledProcessError as error:
        log_error_exit(
            env,
            f"Electrophysiology chunker execution failure. Error was:\n{error}",
            loris_core.exitcode.CHUNK_CREATION_FAILURE,
        )

    if not chunk_path.is_dir():
        log_error_exit(
            env,
            f"Chunk creation failed, directory '{chunk_path}' does not exist.",
            loris_core.exitcode.CHUNK_CREATION_FAILURE,
        )

    register_physio_file_parameter(
        env,
        physio_file,
        'electrophysiology_chunked_dataset_path',
        chunk_path.relative_to(data_dir_path),
    )

    env.db.commit()


def get_dataset_chunks_dir_path(env: Env, physio_file: DbPhysioFile):
    """
    Get the chunks directory path of the dataset of a physiological file, creating that directory
    if it does not exist.
    """

    # The first part of the physiological file path is assumed to be the BIDS imports directory
    # name. The second part of the physiological file path is assumed to be the dataset name.
    ephys_chunks_dir_path = get_ephys_chunks_dir_path_config(env)
    if ephys_chunks_dir_path is None:
        data_dir_path = get_data_dir_path_config(env)
        ephys_chunks_dir_path = data_dir_path / physio_file.path.parts[0]

    eeg_chunks_path = ephys_chunks_dir_path / f'{physio_file.path.parts[1]}_chunks'
    eeg_chunks_path.mkdir(exist_ok=True)
    return eeg_chunks_path
