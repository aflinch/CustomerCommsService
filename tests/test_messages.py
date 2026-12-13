def _create_template(client, auth_headers, template_payload):
    response = client.post("/templates", json=template_payload, headers=auth_headers)
    assert response.status_code == 201
    return response.json()


def test_send_message_renders_and_succeeds(client, auth_headers, template_payload):
    _create_template(client, auth_headers, template_payload)
    response = client.post(
        "/messages",
        headers={**auth_headers, "Idempotency-Key": "demo-1"},
        json={
            "template": "welcome",
            "channel": "email",
            "to": "ada@example.com",
            "vars": {"name": "Ada"},
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "sent"
    assert body["recipient"] == "ada@example.com"


def test_send_is_idempotent(client, auth_headers, template_payload):
    _create_template(client, auth_headers, template_payload)
    payload = {
        "template": "welcome",
        "channel": "email",
        "to": "ada@example.com",
        "vars": {"name": "Ada"},
    }
    headers = {**auth_headers, "Idempotency-Key": "same-key"}
    first = client.post("/messages", headers=headers, json=payload)
    second = client.post("/messages", headers=headers, json=payload)
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]


def test_missing_variable_is_unprocessable(client, auth_headers, template_payload):
    _create_template(client, auth_headers, template_payload)
    response = client.post(
        "/messages",
        headers=auth_headers,
        json={
            "template": "welcome",
            "channel": "email",
            "to": "ada@example.com",
            "vars": {},
        },
    )
    assert response.status_code == 422


def test_unknown_template_is_not_found(client, auth_headers):
    response = client.post(
        "/messages",
        headers=auth_headers,
        json={"template": "nope", "channel": "email", "to": "a@b.com", "vars": {}},
    )
    assert response.status_code == 404


def test_notification_history(client, auth_headers, template_payload):
    _create_template(client, auth_headers, template_payload)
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
    history = client.get("/notifications?client_id=ada@example.com", headers=auth_headers)
    assert history.status_code == 200
    assert len(history.json()) == 1
