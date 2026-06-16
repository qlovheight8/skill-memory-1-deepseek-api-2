import asyncio
import json

from sqlalchemy import func, select

from app.database.models.generation import GenerationSource
from app.database.models.retrieval import RetrievalDocument, SearchResult
from app.database.repositories.retrieval import RetrievalRepository
from app.database.repositories.scripts import ScriptRepository
from app.database.session import get_session_factory
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.generations import GenerationRequest
from app.schemas.scripts import ScriptCreate
from app.services.retrieval_service import LocalSemanticRetriever
from app.tools.web_search import FixtureSearchProvider
from app.workflows.copywriting import CopywritingWorkflow

SCRIPT_NAME = "阶段3真实验收-空资料本"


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
        if not scripts.get_by_name(SCRIPT_NAME):
            scripts.create(ScriptCreate(name=SCRIPT_NAME, summary="用于搜索验收", tags=["情感"]))
        retrieval = RetrievalRepository(session)
        retrieval.index_document(
            source_type="case_insight",
            source_id=3001,
            title="阶段3情感案例",
            text="情感沉浸 告别 选择",
            tags=["情感"],
        )
        similar = LocalSemanticRetriever(retrieval).search("情感告别", limit=1)
        llm = FakeLLM()
        result = await CopywritingWorkflow(session, llm, FixtureSearchProvider()).run(
            GenerationRequest(script_name=SCRIPT_NAME, allow_web_search=True)
        )
        output = {
            "status": result.status,
            "variant_count": len(result.variants),
            "search_result_ids": result.trace["search_result_ids"],
            "search_results_saved": session.scalar(select(func.count()).select_from(SearchResult)),
            "generation_sources_saved": session.scalar(
                select(func.count()).select_from(GenerationSource)
            ),
            "documents_indexed": session.scalar(
                select(func.count()).select_from(RetrievalDocument)
            ),
            "similar_source_id": similar[0].document.source_id if similar else None,
            "web_material_in_writer_context": "未验证联网资料" in llm.messages[1].content,
        }
        print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
