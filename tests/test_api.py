from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_public():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_studio_home_serves_mobile_workspace():
    response = client.get("/")
    assert response.status_code == 200
    assert "DigiSone AI Studio" in response.text
    assert "Create a task" in response.text


def test_engine_catalog_has_ten_entries():
    response = client.get("/v1/engines")
    assert response.status_code == 200
    assert len(response.json()["engines"]) == 10


def test_task_create_and_read_is_durable_queue_submission():
    created = client.post("/v1/tasks", json={"goal": "Create an image"})
    assert created.status_code == 202
    task = created.json()
    assert task["status"] == "queued"
    task_id = task["id"]
    fetched = client.get(f"/v1/tasks/{task_id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "queued"


def test_tool_endpoint_rejects_unknown_tool():
    response = client.post(
        "/v1/tools/call",
        json={"name": "system.shell", "arguments": {"text": "whoami"}},
    )
    assert response.status_code == 422



def test_task_endpoint_rejects_whitespace_only_goal():
    response = client.post("/v1/tasks", json={"goal": "   "})
    assert response.status_code == 422


def test_task_endpoint_rejects_unexpected_request_fields():
    response = client.post("/v1/tasks", json={"goal": "Build", "admin": True})
    assert response.status_code == 422
