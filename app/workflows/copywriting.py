from sqlalchemy.orm import Session

from app.agents.reviewer import ReviewerAgent
from app.agents.writer import WriterAgent
from app.database.repositories.assistants import AssistantRepository
from app.database.repositories.generations import GenerationRepository
from app.database.repositories.growth import GrowthRepository
from app.database.repositories.retrieval import RetrievalRepository
from app.database.repositories.scripts import ScriptRepository
from app.experts.router import select_expert
from app.llm.gateway import LLMGateway
from app.schemas.generations import (
    GeneratedVariant,
    GenerationRequest,
    GenerationResponse,
    SelectedExpert,
)
from app.services.search_service import SearchService
from app.skills.loader import load_skill
from app.tools.web_search import DisabledSearchProvider, WebSearchProvider


class CopywritingWorkflow:
    def __init__(
        self,
        session: Session,
        llm: LLMGateway,
        search_provider: WebSearchProvider | None = None,
    ) -> None:
        self._session = session
        self._assistants = AssistantRepository(session)
        self._scripts = ScriptRepository(session)
        self._generations = GenerationRepository(session)
        self._growth = GrowthRepository(session)
        self._retrieval = RetrievalRepository(session)
        self._writer = WriterAgent(llm)
        self._reviewer = ReviewerAgent()
        self._search_provider = search_provider or DisabledSearchProvider()

    async def run(self, request: GenerationRequest) -> GenerationResponse:
        script = self._scripts.get_by_name(request.script_name)
        if not script:
            raise ValueError(f"Script not found: {request.script_name}")
        assistant = None
        if request.assistant_id is not None:
            assistant = self._assistants.get(request.assistant_id)
            if not assistant:
                raise ValueError(f"Assistant not found: {request.assistant_id}")
            if assistant.status != "active":
                raise ValueError(f"Assistant is not active: {request.assistant_id}")

        selection = select_expert(script.tags, request.user_instruction, request.expert_id)
        skill_name = "douyin_copywriting"
        if skill_name not in selection.expert.allowed_skills:
            raise ValueError(f"Expert does not allow skill: {skill_name}")
        skill = load_skill(skill_name)
        public_materials = [
            item.content for item in self._scripts.materials(script.id, spoiler_level="public")
        ]
        search_results = []
        warnings: list[str] = []
        if not public_materials and request.allow_web_search:
            search_results = SearchService(self._session, self._search_provider).search(
                script.name,
                max_results=3,
                persist=True,
            )
            public_materials.extend(
                [
                    f"未验证联网资料：{item.title}。{item.snippet}"
                    for item in search_results
                    if item.conflict_status == "none"
                ]
            )
            if not search_results:
                warnings.append("允许联网搜索，但当前搜索提供方未返回资料")
            if any(item.conflict_status != "none" for item in search_results):
                warnings.append("联网资料存在潜在冲突，已从写作上下文排除")
        spoiler_materials = [
            item.content for item in self._scripts.materials(script.id, spoiler_level="spoiler")
        ]
        active_memories = self._growth.active_memories(
            assistant_id=request.assistant_id,
            topic=script.name,
            content_type="script_copywriting",
        )
        active_memory_texts = [item.content for item in active_memories]
        if assistant:
            forbidden_rules = "；".join(assistant.forbidden_rules) or "未设置"
            active_memory_texts.insert(
                0,
                (
                    f"写作助手：{assistant.name}；平台：{assistant.platform}；"
                    f"默认字数：{assistant.default_word_count}；"
                    f"目标读者：{assistant.target_audience or '未设置'}；"
                    f"风格：{assistant.style_profile or '未设置'}；"
                    f"禁忌：{forbidden_rules}"
                ),
            )
        trace: dict[str, object] = {
            "assistant_id": request.assistant_id,
            "expert_id": selection.expert.id,
            "expert_version": selection.expert.version,
            "skill": skill_name,
            "skill_version": "1.0.0",
            "memory_ids": [item.id for item in active_memories],
            "search_result_ids": [item.id for item in search_results],
            "public_material_ids": [
                item.id for item in self._scripts.materials(script.id, spoiler_level="public")
            ],
        }
        task = self._generations.create_task(
            script_id=script.id,
            assistant_id=request.assistant_id,
            platform=request.platform,
            user_instruction=request.user_instruction,
            expert_id=selection.expert.id,
            expert_version=selection.expert.version,
            trace=trace,
        )
        for result in search_results:
            self._retrieval.add_generation_source(
                task_id=task.id,
                source_type="search_result",
                source_id=result.id,
                title=result.title,
                url=result.url,
                confidence=result.confidence,
            )
        try:
            drafts = await self._writer.generate(
                script_name=script.name,
                summary=script.summary,
                public_materials=public_materials,
                expert=selection.expert,
                skill=skill,
                active_memories=active_memory_texts,
                instruction=request.user_instruction,
                variant_count=request.variant_count,
            )
            variants: list[GeneratedVariant] = []
            for index, draft in enumerate(drafts, start=1):
                review = self._reviewer.review(draft, spoiler_materials)
                issues = [issue.model_dump() for issue in review.issues]
                item = self._generations.add_content(
                    task.id,
                    index,
                    draft,
                    "passed" if review.passed else "blocked",
                    issues,
                )
                if not review.passed:
                    warnings.append(f"候选版本 {index} 未通过审核")
                variants.append(
                    GeneratedVariant(
                        id=item.id,
                        content=item.content,
                        review_status=item.review_status,
                        review_issues=item.review_issues,
                    )
                )
            self._generations.complete(task)
        except Exception as exc:
            self._session.rollback()
            persisted_task = self._session.get(type(task), task.id)
            if persisted_task:
                self._generations.fail(persisted_task, type(exc).__name__)
            raise

        return GenerationResponse(
            task_id=task.id,
            status=task.status,
            selected_expert=SelectedExpert(
                id=selection.expert.id,
                version=selection.expert.version,
                reason=selection.reason,
            ),
            variants=variants,
            warnings=warnings,
            trace=trace,
        )
