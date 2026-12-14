from app.models import Notification, SendJob
from app.providers.base import SendResult
from app.workers.send_worker import process_one


def _send(client, auth_headers, template_payload):
    client.post("/templates", json=template_payload, headers=auth_headers)
    resp = client.post(
        "/messages",
        headers=auth_headers,
        json={
            "template": "welcome",
            "channel": "email",
            "to": "ada@example.com",
            "vars": {"name": "Ada"},
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_worker_sends_queued_message(client, auth_headers, template_payload, db_session):
    created = _send(client, auth_headers, template_payload)
    assert created["status"] == "queued"

    assert process_one(db_session) is True

    db_session.expire_all()
    notification = db_session.get(Notification, created["id"])
    assert notification.status == "sent"
    job = db_session.query(SendJob).filter_by(notification_id=created["id"]).one()
    assert job.status == "done"


def test_worker_marks_job_dead_on_provider_failure(
    client, auth_headers, template_payload, db_session, monkeypatch
):
    created = _send(client, auth_headers, template_payload)

    class FailingProvider:
        name = "failing"

        def send(self, *, to, subject, body):
            return SendResult(ok=False, provider=self.name, error="boom")

    monkeypatch.setattr(
        "app.services.dispatch.get_provider", lambda channel: FailingProvider()
    )

    assert process_one(db_session) is True

    db_session.expire_all()
    notification = db_session.get(Notification, created["id"])
    assert notification.status == "failed"
    job = db_session.query(SendJob).filter_by(notification_id=created["id"]).one()
    assert job.status == "dead"
    assert job.last_error == "boom"
