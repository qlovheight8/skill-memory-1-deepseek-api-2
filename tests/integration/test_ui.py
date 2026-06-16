from fastapi.testclient import TestClient

from app.api.main import app


def test_minimal_testing_ui_is_available() -> None:
    with TestClient(app) as client:
        response = client.get("/ui")

    assert response.status_code == 200
    assert "剧本杀文案智能体测试后台" in response.text
    assert "/api/v1/generations" in response.text
    assert "X-API-Key" in response.text
