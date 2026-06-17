from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.models import (
    CaseInsight,
    CleanupAuditLog,
    ContentFeedback,
    GeneratedContent,
    GenerationSource,
    GenerationTask,
    MemoryEvent,
    MemoryEvidence,
    MemoryItem,
    RetrievalDocument,
    Script,
    ScriptMaterial,
    SearchResult,
    StyleSignal,
    SystemEvent,
    WritingAssistant,
    WritingCase,
    WritingExpert,
)
from scripts.delivery_reset import count_delivery_rows, reset_delivery_data


def test_delivery_reset_clears_business_data_and_preserves_schema(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'delivery-reset.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        _seed_delivery_data(session)
        before_counts = count_delivery_rows(session)
        assert all(count > 0 for count in before_counts.values())

        deleted_counts = reset_delivery_data(session)
        after_counts = count_delivery_rows(session)

        assert deleted_counts == before_counts
        assert all(count == 0 for count in after_counts.values())
        assistant = WritingAssistant(name="交付后新助手", platform="toutiao")
        session.add(assistant)
        session.commit()
        session.refresh(assistant)
        assert assistant.id == 1


def _seed_delivery_data(session: Session) -> None:
    assistant = WritingAssistant(name="测试助手", platform="toutiao")
    session.add(assistant)
    session.flush()
    expert = WritingExpert(
        assistant_id=assistant.id,
        name="测试专家",
        expert_type="news",
    )
    session.add(expert)
    script = Script(name="测试剧本", summary="测试摘要", tags=["test"])
    session.add(script)
    session.flush()
    script_material = ScriptMaterial(
        script_id=script.id,
        content="测试资料",
        source_title="测试来源",
    )
    session.add(script_material)
    case = WritingCase(
        assistant_id=assistant.id,
        expert_id=expert.id,
        memory_scope="expert",
        title="测试案例",
        content="测试案例内容",
        platform="toutiao",
    )
    session.add(case)
    session.flush()
    insight = CaseInsight(
        case_id=case.id,
        summary="测试洞察",
        techniques=[{"name": "test"}],
        tone_tags=["test"],
        structure={"opening": "test"},
        risks=[],
    )
    session.add(insight)
    memory = MemoryItem(
        assistant_id=assistant.id,
        expert_id=expert.id,
        memory_type="expert_style",
        scope="expert",
        content="测试记忆",
        status="active",
        confidence=0.8,
        evidence_count=1,
        metadata_json={},
    )
    session.add(memory)
    session.flush()
    session.add(
        MemoryEvidence(
            memory_id=memory.id,
            evidence_type="case_insight",
            evidence_id=insight.id,
        )
    )
    session.add(
        MemoryEvent(
            memory_id=memory.id,
            event_type="created",
            to_status="active",
        )
    )
    task = GenerationTask(
        assistant_id=assistant.id,
        writing_expert_id=expert.id,
        content_type="article",
        script_id=script.id,
        platform="toutiao",
        user_instruction="测试生成",
        selected_expert_id=str(expert.id),
        selected_expert_version="db",
        status="completed",
        trace={"memory_ids": [memory.id]},
    )
    session.add(task)
    session.flush()
    content = GeneratedContent(
        task_id=task.id,
        variant_index=0,
        content="测试内容",
        review_status="passed",
        review_issues=[],
    )
    session.add(content)
    session.flush()
    session.add(
        ContentFeedback(
            generated_content_id=content.id,
            rating="good",
            reason_tags=["test"],
        )
    )
    session.add(
        StyleSignal(
            assistant_id=assistant.id,
            writing_expert_id=expert.id,
            generated_content_id=content.id,
            expert_id=str(expert.id),
            expert_version="db",
            rating="good",
            signal_type="positive",
            reason_tags=["test"],
            weight=1.0,
        )
    )
    session.add(
        GenerationSource(
            task_id=task.id,
            source_type="search",
            source_id=1,
            title="测试来源",
        )
    )
    session.add(
        SearchResult(
            query="测试",
            title="测试搜索",
            snippet="测试摘要",
            url="https://example.com",
            provider="test",
        )
    )
    session.add(
        RetrievalDocument(
            source_type="case",
            source_id=case.id,
            title="测试检索文档",
            text="测试文本",
            tags=["test"],
            content_hash="test-hash",
        )
    )
    session.add(
        CleanupAuditLog(
            resource_type="memories",
            resource_id=memory.id,
            action="permanent_delete",
            status="completed",
            metadata_json={},
        )
    )
    session.add(SystemEvent(event_type="test"))
    session.commit()

    assert session.scalar(select(WritingAssistant).where(WritingAssistant.id == assistant.id))
