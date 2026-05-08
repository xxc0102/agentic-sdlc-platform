from __future__ import annotations

from app.graph.nodes import route_after_gate


def test_build_failure_routes_to_implementation():
    assert route_after_gate({"build_passed": False}) == "implementation"


def test_test_failure_routes_to_implementation():
    assert route_after_gate({"build_passed": True, "test_passed": False}) == "implementation"


def test_review_failure_routes_to_implementation():
    assert (
        route_after_gate({"build_passed": True, "test_passed": True, "review_passed": False})
        == "implementation"
    )


def test_successful_deploy_routes_to_acceptance_report():
    assert (
        route_after_gate(
            {
                "build_passed": True,
                "test_passed": True,
                "review_passed": True,
                "deploy_passed": True,
            }
        )
        == "acceptance_report"
    )


def test_retry_overflow_routes_to_failed():
    assert (
        route_after_gate(
            {
                "build_passed": True,
                "test_passed": True,
                "review_passed": True,
                "deploy_passed": False,
                "retry_count": 2,
                "max_retries": 2,
            }
        )
        == "failed"
    )

