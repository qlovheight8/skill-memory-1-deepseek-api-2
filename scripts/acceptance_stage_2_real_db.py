import asyncio
import json
from typing import cast

from sqlalchemy import func, select

from app.database.models.growth import CaseInsight, MemoryItem, WritingCase
from app.database.repositories.growth import GrowthRepository
from app.database.repositories.scripts import ScriptRepository
from app.database.session import get_session_factory
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.cases import CaseCreate
from app.schemas.generations import GenerationRequest
from app.schemas.scripts import MaterialCreate, ScriptCreate
from app.services.insight_extractor import CaseInsightExtractor
from app.workflows.copywriting import CopywritingWorkflow

SCRIPT_NAME = "阶段2真实验收-童话镇"


class FakeLLM:
    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages = messages
        return ChatResult(
            content=json.dumps({"variants": ["版本一", "版本二", "版本三"]}, ensure_ascii=False),
            model="fake",
        )


async def main() -> None:
    with get_session_factory()() as session:
        scripts = ScriptRepository(session)
        script = scripts.get_by_name(SCRIPT_NAME)
        if not script:
            script = scripts.create(
                ScriptCreate(name=SCRIPT_NAME, summary="阶段2验收用情感故事", tags=["情感"])
            )
            scripts.add_material(
                script.id,
                MaterialCreate(content="适合沉浸体验玩家", source_title="阶段2验收资料"),
            )

        growth = GrowthRepository(session)
        case = growth.create_case(
            payload=CaseCreate(
                title="阶段2真实验收案例",
                content="如果你今晚要告别过去，你会来吗？适合情感玩家。一起组队。",
                platform="douyin",
                script_tags=["情感"],
                quality_score=9,
            )
        )
        draft = CaseInsightExtractor().extract(case)
        insight = growth.create_insight(
            case_id=case.id,
            summary=draft.summary,
            techniques=draft.techniques,
            tone_tags=draft.tone_tags,
            structure=draft.structure,
            risks=draft.risks,
        )
        memory = growth.create_memory(
            memory_type=draft.memory_type,
            content=draft.memory_content,
            confidence=draft.confidence,
            metadata_json={"case_id": case.id},
            evidence_type="case_insight",
            evidence_id=insight.id,
        )
        candidate_status = memory.status
        llm = FakeLLM()
        candidate_result = await CopywritingWorkflow(session, llm).run(
            GenerationRequest(script_name=SCRIPT_NAME)
        )
        candidate_memory_ids = cast(list[int], candidate_result.trace["memory_ids"])
        candidate_used = memory.id in candidate_memory_ids
        growth.transition_memory(memory.id, "active", note="阶段2真实验收批准")
        llm = FakeLLM()
        active_result = await CopywritingWorkflow(session, llm).run(
            GenerationRequest(script_name=SCRIPT_NAME)
        )
        output = {
            "case_saved": session.scalar(
                select(func.count()).select_from(WritingCase).where(WritingCase.id == case.id)
            )
            == 1,
            "insight_saved": session.scalar(
                select(func.count()).select_from(CaseInsight).where(CaseInsight.id == insight.id)
            )
            == 1,
            "candidate_status": candidate_status,
            "candidate_used_before_approval": candidate_used,
            "active_memory_used_after_approval": memory.id
            in cast(list[int], active_result.trace["memory_ids"]),
            "memory_count": session.scalar(select(func.count()).select_from(MemoryItem)),
        }
        print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
