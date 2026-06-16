import json

from pydantic import BaseModel, Field, ValidationError

from app.experts.schema import ExpertDefinition
from app.llm.gateway import LLMGateway, LLMProviderError
from app.llm.schemas import ChatMessage


class Drafts(BaseModel):
    variants: list[str] = Field(min_length=1)


class WriterAgent:
    def __init__(self, llm: LLMGateway) -> None:
        self._llm = llm

    async def generate(
        self,
        *,
        script_name: str,
        summary: str,
        public_materials: list[str],
        expert: ExpertDefinition,
        skill: str,
        active_memories: list[str],
        instruction: str | None,
        variant_count: int,
    ) -> list[str]:
        prompt = {
            "task": "生成剧本杀抖音宣传文案",
            "script_name": script_name,
            "summary": summary,
            "public_materials": public_materials,
            "expert": expert.model_dump(),
            "skill": skill,
            "active_memories": active_memories,
            "user_instruction": instruction,
            "variant_count": variant_count,
            "output_schema": {"variants": ["文案字符串"]},
        }
        result = await self._llm.chat(
            [
                ChatMessage(
                    role="system",
                    content="你是剧本杀店铺文案作者。严格只使用公开资料并输出 JSON。",
                ),
                ChatMessage(role="user", content=json.dumps(prompt, ensure_ascii=False)),
            ]
        )
        try:
            drafts = Drafts.model_validate_json(result.content)
        except ValidationError as exc:
            raise LLMProviderError("Writer returned invalid structured output") from exc
        if len(drafts.variants) < variant_count:
            raise LLMProviderError("Writer returned fewer variants than requested")
        return drafts.variants[:variant_count]
