from fastapi.testclient import TestClient

from app.api.main import app


def test_minimal_testing_ui_redirects_to_dashboard() -> None:
    with TestClient(app) as client:
        response = client.get("/ui")

    assert response.status_code == 200
    assert "写作助手测试后台" in response.text
    assert "/ui/articles" in response.text
    assert "剧本杀分支" not in response.text
    assert "剧本资料库" in response.text
    assert "X-API-Key" in response.text


def test_ui_subpages_are_separate_and_show_required_fields() -> None:
    with TestClient(app) as client:
        assistants = client.get("/ui/assistants")
        articles = client.get("/ui/articles")
        memories = client.get("/ui/memories")
        training = client.get("/ui/training")
        trash = client.get("/ui/trash")

    assert assistants.status_code == 200
    assert "助手名称 <span class=\"required\">*</span>" in assistants.text
    assert "创建助手" in assistants.text

    assert articles.status_code == 200
    assert "标题 / 主题 / 剧本名 <span class=\"required\">*</span>" in articles.text
    assert "剧本杀文案" in articles.text
    assert "生成追踪" in articles.text
    assert "提交中..." in articles.text

    assert memories.status_code == 200
    assert "已启用记忆 active" in memories.text
    assert "已归档" in memories.text
    assert "status=active" in memories.text

    assert training.status_code == 200
    assert 'page === "training" && valueOf("trainingAssistantId")' in training.text
    assert "训练维度覆盖" in training.text
    assert "记忆效果" in training.text
    assert "训练建议" in training.text

    assert trash.status_code == 200
    assert "回收站" in trash.text
    assert "status=deleted" in trash.text
    assert "恢复为停用" in trash.text
    assert "永久删除预检" in trash.text
    assert "请输入确认词：永久删除" in trash.text
