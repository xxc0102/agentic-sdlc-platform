from __future__ import annotations

from app.workflows.sdlc_workflow import SDLCWorkflow


def test_workflow_type_is_defined():
    assert SDLCWorkflow.__name__ == "SDLCWorkflow"

