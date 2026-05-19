from __future__ import annotations

from app.workflows.temporal_history import TemporalActivityRef, bind_temporal_activity_refs


def test_bind_temporal_activity_refs_keeps_temporal_generated_ids():
    step_names = [
        "intake",
        "spec_generation",
        "spec_waiting",
        "planning",
        "plan_generation",
        "prepare_worktree",
        "implementation",
        "build_gate",
        "test_gate",
        "review_gate",
        "deploy_gate",
        "pr_review_draft",
        "acceptance_report",
        "archive",
    ]
    activity_refs = [
        TemporalActivityRef(scheduled_event_id=5, activity_id="1", activity_type="create_run_record"),
        TemporalActivityRef(scheduled_event_id=11, activity_id="2", activity_type="generate_spec"),
        TemporalActivityRef(scheduled_event_id=17, activity_id="3", activity_type="mark_run_status"),
        TemporalActivityRef(scheduled_event_id=27, activity_id="4", activity_type="mark_run_status"),
        TemporalActivityRef(scheduled_event_id=33, activity_id="5", activity_type="generate_plan"),
        TemporalActivityRef(scheduled_event_id=39, activity_id="6", activity_type="prepare_worktree"),
        TemporalActivityRef(scheduled_event_id=45, activity_id="7", activity_type="run_codex_implementation"),
        TemporalActivityRef(scheduled_event_id=51, activity_id="8", activity_type="run_build_gate"),
        TemporalActivityRef(scheduled_event_id=57, activity_id="9", activity_type="run_test_gate"),
        TemporalActivityRef(scheduled_event_id=63, activity_id="10", activity_type="run_review_gate"),
        TemporalActivityRef(scheduled_event_id=69, activity_id="11", activity_type="run_deploy_gate"),
        TemporalActivityRef(scheduled_event_id=75, activity_id="12", activity_type="generate_pr_review_draft"),
        TemporalActivityRef(scheduled_event_id=81, activity_id="13", activity_type="generate_acceptance_report"),
        TemporalActivityRef(scheduled_event_id=87, activity_id="14", activity_type="archive_run"),
    ]

    bindings = bind_temporal_activity_refs(step_names, activity_refs)

    assert bindings[0] == activity_refs[0]
    assert bindings[2] == activity_refs[2]
    assert bindings[3] == activity_refs[3]
    assert bindings[6] == activity_refs[6]
    assert bindings[13] == activity_refs[13]


def test_bind_temporal_activity_refs_leaves_unmatched_steps_empty():
    bindings = bind_temporal_activity_refs(
        ["custom_waiting_step"],
        [TemporalActivityRef(scheduled_event_id=5, activity_id="1", activity_type="create_run_record")],
    )

    assert bindings == [None]
