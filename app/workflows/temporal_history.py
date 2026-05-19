from __future__ import annotations

from dataclasses import dataclass

from temporalio.client import Client

from app.workflows.step_catalog import temporal_activity_types_for_step


@dataclass(frozen=True)
class TemporalActivityRef:
    scheduled_event_id: int
    activity_id: str
    activity_type: str


def bind_temporal_activity_refs(
    step_names: list[str],
    activity_refs: list[TemporalActivityRef],
) -> list[TemporalActivityRef | None]:
    used_indexes: set[int] = set()
    bindings: list[TemporalActivityRef | None] = []

    for step_name in step_names:
        expected_activity_types = set(temporal_activity_types_for_step(step_name))
        matched_index = None
        for index, activity_ref in enumerate(activity_refs):
            if index in used_indexes:
                continue
            if activity_ref.activity_type in expected_activity_types:
                matched_index = index
                break

        if matched_index is None:
            bindings.append(None)
            continue

        used_indexes.add(matched_index)
        bindings.append(activity_refs[matched_index])

    return bindings


async def fetch_temporal_activity_refs(
    temporal_address: str,
    workflow_id: str,
) -> list[TemporalActivityRef]:
    client = await Client.connect(temporal_address)
    handle = client.get_workflow_handle(workflow_id)
    activity_refs: list[TemporalActivityRef] = []
    async for event in handle.fetch_history_events():
        attrs = event.activity_task_scheduled_event_attributes
        activity_id = attrs.activity_id
        activity_type = attrs.activity_type.name
        if activity_id and activity_type:
            activity_refs.append(
                TemporalActivityRef(
                    scheduled_event_id=event.event_id,
                    activity_id=activity_id,
                    activity_type=activity_type,
                )
            )
    return activity_refs
