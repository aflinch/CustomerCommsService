def test_create_template_requires_api_key(client, template_payload):
    response = client.post("/templates", json=template_payload)
    assert response.status_code == 401


def test_create_and_get_template(client, auth_headers, template_payload):
    created = client.post("/templates", json=template_payload, headers=auth_headers)
    assert created.status_code == 201
    body = created.json()
    assert body["id"] > 0
    assert body["name"] == "welcome"

    fetched = client.get(f"/templates/{body['id']}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "welcome"


def test_duplicate_template_conflicts(client, auth_headers, template_payload):
    client.post("/templates", json=template_payload, headers=auth_headers)
    response = client.post("/templates", json=template_payload, headers=auth_headers)
    assert response.status_code == 409


def test_missing_template_returns_404(client, auth_headers):
    response = client.get("/templates/9999", headers=auth_headers)
    assert response.status_code == 404
