import asyncio
import json

from sqlalchemy import func, select

from app.config import get_settings
from app.database.models.generation import GeneratedContent, GenerationTask
from app.database.repositories.scripts import ScriptRepository
from app.database.session import get_session_factory
from app.llm.deepseek import DeepSeekGateway
from app.schemas.generations import GenerationRequest
from app.schemas.scripts import MaterialCreate, ScriptCreate
from app.workflows.copywriting import CopywritingWorkflow

SCRIPT_NAME = "阶段1真实验收-童话镇"


async def main() -> None:
    with get_session_factory()() as session:
        repository = ScriptRepository(session)
        script = repository.get_by_name(SCRIPT_NAME)
        if not script:
            script = repository.create(
                ScriptCreate(
                    name=SCRIPT_NAME,
                    summary="一场关于选择、告别与重新理解童话的沉浸式体验。",
                    tags=["情感", "沉浸"],
                )
            )
            repository.add_material(
                script.id,
                MaterialCreate(
                    content="适合喜欢情绪沉浸、人物关系和故事体验的玩家。",
                    source_title="阶段1真实验收资料",
                    is_verified=True,
                ),
            )
            repository.add_material(
                script.id,
                MaterialCreate(
                    content="隐藏验收剧透字符串-不得出现在文案中",
                    spoiler_level="spoiler",
                    source_title="阶段1真实验收剧透资料",
                    is_verified=True,
                ),
            )

        result = await CopywritingWorkflow(session, DeepSeekGateway(get_settings())).run(
            GenerationRequest(
                script_name=SCRIPT_NAME,
                user_instruction="真诚克制，适合抖音口播，200字以内",
                variant_count=3,
            )
        )
        task_count = session.scalar(
            select(func.count())
            .select_from(GenerationTask)
            .where(GenerationTask.id == result.task_id)
        )
        content_count = session.scalar(
            select(func.count())
            .select_from(GeneratedContent)
            .where(GeneratedContent.task_id == result.task_id)
        )
        output = {
            "task_id": result.task_id,
            "status": result.status,
            "expert": result.selected_expert.id,
            "variant_count": len(result.variants),
            "review_statuses": [item.review_status for item in result.variants],
            "spoiler_leaked": any(
                "隐藏验收剧透字符串" in item.content for item in result.variants
            ),
            "task_saved": task_count == 1,
            "contents_saved": content_count == 3,
            "trace": result.trace,
        }
        print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
