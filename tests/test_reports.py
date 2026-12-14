from app.workers.send_worker import process_one


def test_daily_report_counts_by_channel(client, auth_headers, template_payload, db_session):
    client.post("/templates", json=template_payload, headers=auth_headers)
    client.post(
        "/messages",
        headers=auth_headers,
        json={
            "template": "welcome",
            "channel": "email",
            "to": "ada@example.com",
            "vars": {"name": "Ada"},
        },
    )
    process_one(db_session)

    response = client.post("/reports/daily", headers=auth_headers)
    assert response.status_code == 200
    report = response.json()
    assert report["by_channel"]["email"]["sent"] == 1
    assert report["totals"]["sent"] == 1
