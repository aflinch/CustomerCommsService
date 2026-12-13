def test_webhook_records_and_dedupes(client):
    event = {
        "message_id": "provider-msg-1",
        "event_type": "delivered",
        "status": "delivered",
        "recipient": "ada@example.com",
    }
    first = client.post("/webhooks/console", json=event)
    assert first.status_code == 202
    assert first.json()["status"] == "recorded"

    second = client.post("/webhooks/console", json=event)
    assert second.status_code == 202
    assert second.json()["status"] == "duplicate"
    assert second.json()["delivery_log_id"] == first.json()["delivery_log_id"]
