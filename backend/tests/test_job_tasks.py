"""Worker regression tests; all provider, DB and Redis I/O is mocked."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.db.models import JobStatus
from app.tasks import job_tasks


@pytest.mark.parametrize(
    ("extracted", "expected_status"),
    [
        ({"title": None, "_raw_response": "sensitive provider output"}, "failed"),
        ({"title": " ", "skills_required": [], "_raw_response": "private"}, "failed"),
        ({"title": "Engineer", "_raw_response": "private"}, "done"),
    ],
)
def test_worker_saves_job_without_raw_output(extracted, expected_status):
    db = MagicMock()
    job = MagicMock()
    details = MagicMock()
    db.query.return_value.filter.return_value.first.side_effect = [job, details]
    with (
        patch.object(job_tasks, "_get_db_session", return_value=db),
        patch.object(job_tasks, "scrape_job_page", AsyncMock(return_value=("<p>Job</p>", "Job"))),
        patch.object(job_tasks, "extract_job_details", AsyncMock(return_value=extracted)),
        patch.object(job_tasks, "_publish_status") as publish,
    ):
        result = job_tasks.process_job_url.run("test-job", "https://example.com", "test-user")

    assert result["status"] == expected_status
    assert details.raw_llm_response is None
    assert job.status == JobStatus.SAVED
    db.commit.assert_called_once()
    db.close.assert_called_once()
    assert publish.call_args.args[1] == expected_status
    assert extracted["_raw_response"] not in str(publish.call_args_list)


def test_failed_event_does_not_expose_provider_error():
    db = MagicMock()
    message = "private sentinel from provider"
    with (
        patch.object(job_tasks, "_get_db_session", return_value=db),
        patch.object(job_tasks, "scrape_job_page", AsyncMock(side_effect=ValueError(message))),
        patch.object(job_tasks, "_publish_status") as publish,
        patch.object(job_tasks.process_job_url, "retry", side_effect=ValueError(message)),
    ):
        with pytest.raises(ValueError):
            job_tasks.process_job_url.run("test-job", "https://example.com", "test-user")
    assert publish.call_args.args[1] == "failed"
    assert message not in str(publish.call_args_list)
    db.close.assert_called_once()
