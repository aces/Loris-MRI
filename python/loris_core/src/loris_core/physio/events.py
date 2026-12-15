from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from loris_core.db.models.bids_event_dataset_mapping import DbBidsEventDatasetMapping
from loris_core.db.models.bids_event_file_mapping import DbBidsEventFileMapping
from loris_core.db.models.bids_file import DbBidsFile
from loris_core.db.models.physio_event_file import DbPhysioEventFile
from loris_core.db.models.physio_file import DbPhysioFile
from loris_core.db.models.physio_task_event import DbPhysioTaskEvent
from loris_core.db.models.physio_task_event_hed import DbPhysioTaskEventHed
from loris_core.db.models.physio_task_event_opt import DbPhysioTaskEventOpt
from loris_core.db.models.project import DbProject
from loris_core.db.queries.hed_schema_node import get_all_hed_schema_nodes
from loris_core.env import Env
from loris_core.physio.hed import TagGroupMember, build_hed_tag_groups


@dataclass
class EventDictFileSource:
    """
    Class representing whether an event dictionary file is dataset-wide or comes from a specific
    acquisition.
    """

    project: DbProject
    physio_file: DbPhysioFile | None

    @staticmethod
    def from_dataset(project: DbProject) -> 'EventDictFileSource':
        """
        Create an event dictionary file source from dataset-wide information.
        """

        return EventDictFileSource(
            project = project,
            physio_file = None,
        )

    @staticmethod
    def from_file(physio_file: DbPhysioFile) -> 'EventDictFileSource':
        """
        Create an event dictionary file source from a specific acquisition file.
        """

        return EventDictFileSource(
            project = physio_file.session.project,
            physio_file = physio_file,
        )


def insert_event_dict_file(
    env: Env,
    bids_info: DbBidsFile,
    source: EventDictFileSource,
    event_file_path: Path,
) -> DbPhysioEventFile:
    """
    Insert an event dictionary file into the LORIS database.
    """

    event_dict_file = DbPhysioEventFile(
        physio_file_id = source.physio_file.id if source.physio_file else None,
        project_id     = source.project.id,
        file_type      = 'json',
        file_path      = event_file_path,
        bids_info_id   = bids_info.id,
    )

    env.db.add(event_dict_file)
    env.db.flush()
    return event_dict_file


def insert_bids_event_mapping(
    env: Env,
    source: EventDictFileSource,
    property_name: str,
    property_value: str,
    level_description: str | None,
    hed_tag_group: list[TagGroupMember],
) -> None:
    """
    Insert BIDS event mappings into the LORIS database.
    """

    for hed_tag_member in hed_tag_group:
        if source.physio_file is None:
            insert_bids_dataset_event_mapping(
                env,
                source.project,
                property_name,
                property_value,
                level_description,
                hed_tag_member,
            )
        else:
            insert_bids_file_event_mapping(
                env,
                source.physio_file,
                property_name,
                property_value,
                level_description,
                hed_tag_member,
            )


def insert_bids_dataset_event_mapping(
    env: Env,
    project: DbProject,
    property_name: str,
    property_value: str,
    level_description: str | None,
    hed_tag_member: TagGroupMember,
) -> DbBidsEventDatasetMapping:
    """
    Insert a dataset-wide BIDS event mapping into the LORIS database.
    """

    mapping = DbBidsEventDatasetMapping(
        project_id         = project.id,
        property_name      = property_name,
        property_value     = property_value,
        description        = level_description,
        hed_tag_id         = hed_tag_member.hed_tag_id,
        tag_value          = hed_tag_member.tag_value,
        has_pairing        = hed_tag_member.has_pairing,
        additional_members = hed_tag_member.additional_members
    )

    env.db.add(mapping)
    env.db.flush()
    return mapping


def insert_bids_file_event_mapping(
    env: Env,
    physio_file: DbPhysioFile,
    property_name: str,
    property_value: str,
    level_description: str | None,
    hed_tag_member: TagGroupMember,
) -> DbBidsEventFileMapping:
    """
    Insert a acquisition-specific BIDS event mapping into the LORIS database.
    """

    mapping = DbBidsEventFileMapping(
        event_file_id      = physio_file.id,
        property_name      = property_name,
        property_value     = property_value,
        description        = level_description,
        hed_tag_id         = hed_tag_member.hed_tag_id,
        tag_value          = hed_tag_member.tag_value,
        has_pairing        = hed_tag_member.has_pairing,
        additional_members = hed_tag_member.additional_members
    )

    env.db.add(mapping)
    env.db.flush()
    return mapping


def parse_and_insert_event_dict(
    env: Env,
    event_dict: dict[str, Any],
    source: EventDictFileSource,
) -> dict[str, dict[str, list[list[TagGroupMember]]]]:
    """
    Parse a BIDS event dictionary and insert its mappings into the LORIS database.
    """

    # This function uses a lot of legacy code and was copied from the `Physiological` class.

    hed_union = get_all_hed_schema_nodes(env.db)

    tag_dict: dict[str, dict[str, list[list[TagGroupMember]]]] = {}

    for event_name, event in event_dict.items():
        tag_dict[event_name] = {}
        # ruff:ignore[doc-line-too-long]
        # TODO: Commented fields below currently not supported
        # description = event_metadata[parameter]['Description'] \
        #     if 'Description' in event_metadata[parameter] \
        #     else None
        # long_name = event_metadata[parameter]['LongName'] if 'LongName' in event_metadata[parameter] else None
        # units = event_metadata[parameter]['Units'] if 'Units' in event_metadata[parameter] else None
        if 'Levels' in event:
            is_categorical = 'Y'
            # value_hed = None
        else:
            is_categorical = 'N'
            # ruff:ignore[doc-line-too-long]
            # value_hed = event_metadata[parameter]['HED'] if 'HED' in event_metadata[parameter] else None

        if is_categorical == 'Y':
            for level_name in event['Levels']:
                tag_dict[event_name][level_name] = []
                level_description = event['Levels'][level_name]
                level_hed = event['HED'][level_name] \
                    if 'HED' in event and level_name in event['HED'] \
                    else None

                if level_hed:
                    tag_groups: list[list[TagGroupMember]] = build_hed_tag_groups(hed_union, level_hed)
                    for tag_group in tag_groups:
                        insert_bids_event_mapping(env, source, event_name, level_name, level_description, tag_group)
                    tag_dict[event_name][level_name] = tag_groups

    return tag_dict


def insert_events_file(
    env: Env,
    physio_file: DbPhysioFile,
    bids_info: DbBidsFile,
    event_file_path: Path,
) -> DbPhysioEventFile:
    """
    Insert an events file into the LORIS database.
    """

    event_dict_file = DbPhysioEventFile(
        physio_file_id = physio_file.id,
        project_id     = physio_file.session.project.id,
        file_type      = 'tsv',
        file_path      = event_file_path,
        bids_info_id   = bids_info.id,
    )

    env.db.add(event_dict_file)
    env.db.flush()
    return event_dict_file


def insert_physio_task_event(
    env: Env,
    physio_file: DbPhysioFile,
    events_file: DbPhysioEventFile,
    onset: Decimal,
    duration: Decimal,
    event_code: int | None,
    event_value: str | None,
    event_sample: int | None,
    event_type: str | None,
    trial_type: str | None,
    response_time: Decimal | None,
) -> DbPhysioTaskEvent:
    """
    Insert a physiological task event into LORIS the database.
    """

    event_task_file = DbPhysioTaskEvent(
        physio_file_id = physio_file.id,
        event_file_id  = events_file.id,
        onset          = onset,
        duration       = duration,
        event_code     = event_code,
        event_value    = event_value,
        event_sample   = event_sample,
        event_type     = event_type,
        trial_type     = trial_type,
        response_time  = response_time,
    )

    env.db.add(event_task_file)
    env.db.flush()

    return event_task_file


def insert_physio_task_event_hed(
    env: Env,
    task_event: DbPhysioTaskEvent,
    hed_tag_member: TagGroupMember,
) -> DbPhysioTaskEventHed:
    """
    Insert a physiological task event HED into the LORIS database.
    """

    task_event_hed = DbPhysioTaskEventHed(
        task_event_id      = task_event.id,
        hed_tag_id         = hed_tag_member.hed_tag_id,
        tag_value          = hed_tag_member.tag_value,
        has_pairing        = hed_tag_member.has_pairing,
        additional_members = hed_tag_member.additional_members,
    )

    env.db.add(task_event_hed)
    env.db.flush()

    return task_event_hed


def insert_physio_task_event_opt(
    env: Env,
    task_event: DbPhysioTaskEvent,
    property_name: str,
    property_value: str | None,
) -> DbPhysioTaskEventOpt:
    """
    Insert a physiological task event option into the LORIS database.
    """

    task_event_opt = DbPhysioTaskEventOpt(
        task_event_id  = task_event.id,
        property_name  = property_name,
        property_value = property_value,
    )

    env.db.add(task_event_opt)
    env.db.flush()

    return task_event_opt
