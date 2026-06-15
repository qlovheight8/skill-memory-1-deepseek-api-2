import asyncio
import json
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.models.generation import ContentFeedback, GeneratedContent, GenerationTask
from app.database.repositories.generations import GenerationRepository
from app.database.repositories.scripts import ScriptRepository
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.feedback import FeedbackCreate
from app.schemas.generations import GenerationRequest
from app.schemas.scripts import MaterialCreate, ScriptCreate
from app.workflows.copywriting import CopywritingWorkflow


class FakeLLM:
    def __init__(self, variants: list[str]) -> None:
        self.variants = variants
        self.messages: list[ChatMessage] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages = messages
        return ChatResult(content=json.dumps({"variants": self.variants}), model="fake")


def create_session(tmp_path: Path) -> Session:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage1.db').as_posix()}")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_generates_three_variants_and_excludes_spoiler_from_writer_context(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    scripts = ScriptRepository(session)
    script = scripts.create(
        ScriptCreate(name="童话镇", summary="一段关于选择与告别的故事", tags=["情感"])
    )
    scripts.add_material(
        script.id,
        MaterialCreate(content="适合喜欢沉浸体验的玩家", source_title="店铺资料", is_verified=True),
    )
    scripts.add_material(
        script.id,
        MaterialCreate(
            content="真正的结局是所有人都没有离开",
            spoiler_level="spoiler",
            source_title="主持人手册",
            is_verified=True,
        ),
    )
    llm = FakeLLM(["安全文案一", "安全文案二", "安全文案三"])

    result = asyncio.run(
        CopywritingWorkflow(session, llm).run(GenerationRequest(script_name="童话镇"))
    )

    assert result.selected_expert.id == "emotion"
    assert len(result.variants) == 3
    assert all(item.review_status == "passed" for item in result.variants)
    writer_prompt = llm.messages[1].content
    assert "适合喜欢沉浸体验的玩家" in writer_prompt
    assert "真正的结局是所有人都没有离开" not in writer_prompt


def test_blocks_spoiler_variant_and_saves_feedback(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    scripts = ScriptRepository(session)
    script = scripts.create(ScriptCreate(name="夜校", summary="校园惊悚故事", tags=["恐怖"]))
    scripts.add_material(
        script.id,
        MaterialCreate(
            content="校长就是幕后真凶",
            spoiler_level="spoiler",
            source_title="主持人手册",
        ),
    )
    llm = FakeLLM(["校长就是幕后真凶", "走廊尽头的灯又亮了", "今晚你敢来吗"])

    result = asyncio.run(
        CopywritingWorkflow(session, llm).run(GenerationRequest(script_name="夜校"))
    )

    assert result.variants[0].review_status == "blocked"
    repository = GenerationRepository(session)
    feedback = repository.add_feedback(
        result.variants[1].id,
        FeedbackCreate(rating="good", reason_tags=["氛围好"], edited_content="灯又亮了"),
    )
    assert session.scalar(select(ContentFeedback).where(ContentFeedback.id == feedback.id))


def test_model_failure_marks_task_failed(tmp_path: Path) -> None:
    class FailingLLM:
        async def chat(self, messages: list[ChatMessage]) -> ChatResult:
            raise RuntimeError("model unavailable")

    session = create_session(tmp_path)
    ScriptRepository(session).create(ScriptCreate(name="失败用例", summary="测试", tags=["欢乐"]))

    try:
        asyncio.run(
            CopywritingWorkflow(session, FailingLLM()).run(
                GenerationRequest(script_name="失败用例")
            )
        )
    except RuntimeError:
        pass

    task = session.scalar(select(GenerationTask))
    assert task is not None
    assert task.status == "failed"
    assert not list(session.scalars(select(GeneratedContent)))
