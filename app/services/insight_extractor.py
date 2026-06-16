import re

from app.database.models.growth import WritingCase


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"[。！？!?；;\n]+", text)
    return [part.strip() for part in parts if part.strip()]


class CaseInsightDraft:
    def __init__(
        self,
        *,
        summary: str,
        techniques: list[dict[str, object]],
        tone_tags: list[str],
        structure: dict[str, object],
        risks: list[str],
        memory_content: str,
        memory_type: str,
        confidence: float,
    ) -> None:
        self.summary = summary
        self.techniques = techniques
        self.tone_tags = tone_tags
        self.structure = structure
        self.risks = risks
        self.memory_content = memory_content
        self.memory_type = memory_type
        self.confidence = confidence


class CaseInsightExtractor:
    def extract(self, case: WritingCase) -> CaseInsightDraft:
        sentences = split_sentences(case.content)
        opening = sentences[0] if sentences else case.content[:60]
        cta = next((item for item in reversed(sentences) if self._looks_like_cta(item)), "")
        tone_tags = self._tone_tags(case.content)
        techniques = [
            {
                "name": "开头钩子",
                "description": f"使用“{opening[:40]}”建立第一眼吸引力",
                "confidence": 0.72,
            }
        ]
        if cta:
            techniques.append(
                {
                    "name": "自然邀约",
                    "description": f"结尾通过“{cta[:40]}”引导组队或到店",
                    "confidence": 0.68,
                }
            )
        risks = ["仅复用结构和表达策略，不复刻原文"]
        if any(word in case.content for word in ("凶手", "真相", "结局")):
            risks.append("案例可能包含关键剧情词，生成时需额外防剧透")
        memory_content = (
            f"{case.platform} 文案可参考该案例的结构：先用“{opening[:30]}”式开头建立代入，"
            f"中段围绕 {', '.join(case.script_tags) or '剧本核心体验'} 展开，"
            "结尾保持自然邀约。"
        )
        confidence = 0.65 + (0.1 if case.quality_score and case.quality_score >= 8 else 0)
        return CaseInsightDraft(
            summary=case.content[:120],
            techniques=techniques,
            tone_tags=tone_tags,
            structure={
                "opening": opening,
                "middle": sentences[1:-1][:3],
                "cta": cta,
            },
            risks=risks,
            memory_content=memory_content,
            memory_type="platform_rule",
            confidence=min(confidence, 0.85),
        )

    def _tone_tags(self, content: str) -> list[str]:
        mapping = {
            "真诚": ("遗憾", "告别", "关系", "选择"),
            "恐怖": ("害怕", "走廊", "门", "黑"),
            "欢乐": ("笑", "整活", "朋友", "离谱"),
            "挑战": ("推理", "机制", "阵营", "博弈"),
        }
        tags = [tag for tag, words in mapping.items() if any(word in content for word in words)]
        return tags or ["通用"]

    def _looks_like_cta(self, sentence: str) -> bool:
        return any(word in sentence for word in ("预约", "组队", "来", "私信", "一起"))

