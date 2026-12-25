from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def test_health_public():
    response=client.get("/health")
    assert response.status_code==200 and response.json()["status"]=="ok"

def test_engine_catalog_has_ten_entries():
    response=client.get("/v1/engines")
    assert response.status_code==200 and len(response.json()["engines"])==10

def test_task_create_and_read():
    created=client.post("/v1/tasks",json={"goal":"Create an image"})
    assert created.status_code==200
    task_id=created.json()["id"]
    assert client.get(f"/v1/tasks/{task_id}").status_code==200

def test_tool_endpoint_rejects_unknown_tool():
    response=client.post("/v1/tools/call",json={"name":"system.shell","arguments":{"text":"whoami"}})
    assert response.status_code==422
