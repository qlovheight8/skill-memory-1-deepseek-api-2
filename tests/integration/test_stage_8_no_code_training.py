import json
from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_llm_gateway
from app.api.main import app
from app.database.base import Base
from app.database.models.growth import MemoryItem
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult


class CapturingArticleLLM:
    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages = messages
        return ChatResult(
            content=json.dumps(
                {
                    "titles": ["这篇种草文为什么更像真人体验"],
                    "content": "先给结论，再讲体验细节，最后给购买建议。",
                },
                ensure_ascii=False,
            ),
            model="fake",
        )


def test_no_code_third_assistant_trains_and_uses_its_own_memory(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage8-no-code-training.db').as_posix()}")
    Base.metadata.create_all(engine)
    llm = CapturingArticleLLM()

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = lambda: llm
    try:
        with TestClient(app) as client:
            toutiao = client.post(
                "/api/v1/assistants",
                json={
                    "name": "今日头条八卦助手",
                    "platform": "toutiao",
                    "style_profile": "强爆点，公开资料评论",
                },
            ).json()
            script = client.post(
                "/api/v1/assistants",
                json={
                    "name": "剧本杀文案助手",
                    "platform": "script_kill",
                    "style_profile": "沉浸感强，不能剧透",
                },
            ).json()
            seeding = client.post(
                "/api/v1/assistants",
                json={
                    "name": "小红书种草助手",
                    "platform": "xiaohongshu",
                    "target_audience": "想快速做消费决策的读者",
                    "style_profile": "真实体验感强，标题要有购买理由",
                    "metadata_json": {
                        "writing_goal": "让读者相信这是一次真实体验后的推荐",
                        "case_extraction_focus": ["标题套路", "体验细节", "转化理由"],
                    },
                },
            ).json()
            toutiao_expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": toutiao["id"],
                    "name": "娱乐爆点专家",
                    "expert_type": "gossip",
                },
            ).json()
            script_expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": script["id"],
                    "name": "恐怖氛围专家",
                    "expert_type": "horror_script",
                },
            ).json()
            seeding_expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": seeding["id"],
                    "name": "真实体验种草专家",
                    "expert_type": "seeding",
                    "style_profile": "先讲痛点，再讲真实体验，最后给购买建议",
                    "structure_rules": ["痛点开头", "体验细节", "购买建议"],
                },
            ).json()

            for assistant, expert, title, content in (
                (
                    toutiao,
                    toutiao_expert,
                    "某明星公开回应争议",
                    "开头先给爆点，但所有判断都来自公开资料。",
                ),
                (
                    script,
                    script_expert,
                    "《问米》恐怖文案",
                    "灯一暗，玩家立刻进入氛围，但不说凶手和真相。",
                ),
                (
                    seeding,
                    seeding_expert,
                    "租房党小家电真实体验",
                    "先说结论，这款小家电适合租房党。但是空间小要先看尺寸。真实体验是清洁方便，最后建议按预算选择。",
                ),
            ):
                case_response = client.post(
                    "/api/v1/cases",
                    json={
                        "assistant_id": assistant["id"],
                        "expert_id": expert["id"],
                        "memory_scope": "expert",
                        "title": title,
                        "content": content,
                        "platform": assistant["platform"],
                        "script_tags": ["训练案例"],
                        "quality_score": 9,
                    },
                )
                assert case_response.status_code == 201
                extraction = client.post(f"/api/v1/cases/{case_response.json()['id']}/extract")
                assert extraction.status_code == 200
                approve = client.post(f"/api/v1/memories/{extraction.json()['memory_id']}/approve")
                assert approve.status_code == 200

            generated = client.post(
                "/api/v1/articles/generate",
                json={
                    "assistant_id": seeding["id"],
                    "expert_id": seeding_expert["id"],
                    "topic": "宿舍小锅真实体验",
                    "word_count": 600,
                },
            )
            assert generated.status_code == 200
            trace = generated.json()["trace"]
            assert len(trace["memory_ids"]) == 1

            training = client.get(f"/api/v1/admin/assistants/{seeding['id']}/training")
            assert training.status_code == 200
            training_body = training.json()
            assert training_body["counts"]["cases"] == 1
            assert training_body["counts"]["active_memories"] == 1
            assert training_body["recent_generations"][0]["memory_ids"] == trace["memory_ids"]
            assert training_body["memory_usage"][0]["memory_id"] == trace["memory_ids"][0]

        with Session(engine) as session:
            used_memory = session.scalar(
                select(MemoryItem).where(MemoryItem.id == trace["memory_ids"][0])
            )
            assert used_memory is not None
            assert used_memory.assistant_id == seeding["id"]
            assert used_memory.expert_id == seeding_expert["id"]
            prompt = llm.messages[1].content
            assert "真实体验种草专家" in prompt
            assert "标题套路" in prompt
            assert "娱乐爆点专家" not in prompt
            assert "恐怖氛围专家" not in prompt
    finally:
        app.dependency_overrides.clear()
