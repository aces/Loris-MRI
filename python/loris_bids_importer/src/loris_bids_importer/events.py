from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from loris_bids_utils.files.events import OPTIONAL_EVENT_FIELDS, BidsEventsTsvFile
from loris_bids_utils.json import BidsJsonFile
from loris_core.db.models.hed_schema_node import DbHedSchemaNode
from loris_core.db.models.physio_event_file import DbPhysioEventFile
from loris_core.db.models.physio_file import DbPhysioFile
from loris_core.db.models.project import DbProject
from loris_core.env import Env
from loris_core.physio.events import (
    EventDictFileSource,
    insert_event_dict_file,
    insert_events_file,
    insert_physio_task_event,
    insert_physio_task_event_hed,
    insert_physio_task_event_opt,
    parse_and_insert_event_dict,
)
from loris_core.physio.hed import TagGroupMember, build_hed_tag_groups, filter_inherited_tags
from loris_core.physio.parameters import insert_physio_project_parameter, register_physio_file_parameter
from loris_utils.crypto import compute_file_blake2b_hash

from loris_bids_importer.copy_files import copy_loris_bids_file, get_loris_bids_root_file_path
from loris_bids_importer.dataset import get_or_create_loris_bids_file
from loris_bids_importer.importer import BidsImporter


def import_bids_root_event_dict_file(
    env: Env,
    importer: BidsImporter,
    project: DbProject,
    bids_event_dict_file: BidsJsonFile,
) -> tuple[DbPhysioEventFile, dict[str, dict[str, list[list[TagGroupMember]]]]]:
    """
    Import a root-level BIDS event dictionary file and its associated HED tags into LORIS.
    """

    loris_event_dict_file_path = get_loris_bids_root_file_path(importer, bids_event_dict_file.path)

    copy_loris_bids_file(importer, bids_event_dict_file.path, loris_event_dict_file_path)

    event_dict_file, hed_tags_dict = insert_bids_event_dict_file(
        env,
        importer,
        EventDictFileSource.from_dataset(project),
        bids_event_dict_file,
        loris_event_dict_file_path,
    )

    env.db.commit()

    return event_dict_file, hed_tags_dict


def insert_bids_event_dict_file(
    env: Env,
    importer: BidsImporter,
    source: EventDictFileSource,
    bids_event_dict_file: BidsJsonFile,
    loris_event_dict_file_path: Path,
) -> tuple[DbPhysioEventFile, dict[str, dict[str, list[list[TagGroupMember]]]]]:
    """
    Insert a BIDS event dictionary file and its associated HED tags into the LORIS database.
    """

    bids_info = get_or_create_loris_bids_file(env, importer, bids_event_dict_file.path, loris_event_dict_file_path)
    event_dict_file = insert_event_dict_file(env, bids_info, source, loris_event_dict_file_path)

    blake2b_hash = compute_file_blake2b_hash(bids_event_dict_file.path)

    hed_tags_dict = parse_and_insert_event_dict(env, bids_event_dict_file.data, source)

    if source.physio_file is not None:
        register_physio_file_parameter(env, source.physio_file, 'event_file_json_blake2b_hash', blake2b_hash)
    else:
        insert_physio_project_parameter(env, source.project.id, 'event_file_json_blake2b_hash', blake2b_hash)

    return event_dict_file, hed_tags_dict


# TODO: This function contains a lot of legacy code and needs to be refactored.
def insert_bids_events_file(
    env: Env,
    importer: BidsImporter,
    physio_file: DbPhysioFile,
    events_file: BidsEventsTsvFile,
    loris_events_file_path: Path,
    dataset_tag_dict: dict[str, Any],
    file_tag_dict: dict[str, Any],
    hed_union: Sequence[DbHedSchemaNode],
):
    """
    Inserts the event information read from the file *events.tsv
    into the physiological_task_event table, linking it to the
    physiological file ID already inserted in physiological_file.

    :param dataset_tag_dict: Dict of dataset-inherited HED tags
    :param file_tag_dict   : Dict of subject-inherited HED tags
    :param hed_union       : Union of HED schemas
    """

    blake2_hash = compute_file_blake2b_hash(events_file.path)

    bids_info = get_or_create_loris_bids_file(env, importer, events_file.path, loris_events_file_path)
    event_file = insert_events_file(env, physio_file, bids_info, loris_events_file_path)

    # insert blake2b hash of task event file into physiological_parameter_file
    register_physio_file_parameter(env, physio_file, 'event_file_blake2b_hash', blake2_hash)

    event_fields = (
        'PhysiologicalFileID', 'Onset',     'Duration',   'TrialType',
        'ResponseTime',        'EventCode', 'EventValue', 'EventSample',
        'EventType',           'FilePath',  'EventFileID'
    )

    # all listed fields
    known_fields = {*event_fields, *OPTIONAL_EVENT_FIELDS}

    for row in events_file.rows:
        # has additional fields?
        additional_fields: dict[str, str] = {}
        for field, value in row.data.items():
            if field not in known_fields and value is not None and value.lower() != 'nan':
                additional_fields[field] = value

        # insert one event and get its db id
        task_event = insert_physio_task_event(
            env,
            physio_file,
            event_file,
            row.onset or Decimal(0),
            row.duration or Decimal(0),
            row.event_code,
            row.event_value,
            row.event_sample,
            row.event_type,
            row.trial_type,
            row.response_time,
        )

        # Insert HED tags after filtering out inherited tags from events.json, so that they are
        # not "duplicated"
        hed = row.data.get('HED')
        if hed is not None and len(hed) > 0 and hed != 'n/a':
            tag_groups = build_hed_tag_groups(hed_union, hed)
            tag_groups_without_inherited = filter_inherited_tags(
                row.data, tag_groups, dataset_tag_dict, file_tag_dict
            )
            for tag_group in tag_groups_without_inherited:  # type: ignore
                for tag_member in tag_group:  # type: ignore
                    insert_physio_task_event_hed(env, task_event, tag_member)  # type: ignore

        # if needed, process additional and unlisted
        # fields and send them in secondary table
        if additional_fields:
            # each additional fields is a new entry
            for add_field, add_value in additional_fields.items():
                insert_physio_task_event_opt(env, task_event, add_field, add_value)
