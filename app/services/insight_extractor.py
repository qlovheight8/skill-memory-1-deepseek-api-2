import re

from app.database.models.assistant import WritingAssistant, WritingExpert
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
        metadata: dict[str, object] | None = None,
    ) -> None:
        self.summary = summary
        self.techniques = techniques
        self.tone_tags = tone_tags
        self.structure = structure
        self.risks = risks
        self.memory_content = memory_content
        self.memory_type = memory_type
        self.confidence = confidence
        self.metadata = metadata or {}


class CaseInsightExtractor:
    def extract(
        self,
        case: WritingCase,
        *,
        assistant: WritingAssistant | None = None,
        expert: WritingExpert | None = None,
    ) -> CaseInsightDraft:
        sentences = split_sentences(case.content)
        opening = sentences[0] if sentences else case.content[:80]
        title_pattern = self._title_pattern(case.title)
        cta = next((item for item in reversed(sentences) if self._looks_like_cta(item)), "")
        turning_point = self._turning_point(sentences)
        tone_tags = self._tone_tags(case.content)
        risks = self._risks(case.content)
        middle = sentences[1:-1][:4]
        dimensions = self._training_dimensions(
            case=case,
            assistant=assistant,
            expert=expert,
            title_pattern=title_pattern,
            opening=opening,
            middle=middle,
            turning_point=turning_point,
            cta=cta,
            tone_tags=tone_tags,
            risks=risks,
        )
        techniques = [
            {
                "name": "title_pattern",
                "description": title_pattern,
                "confidence": 0.72,
            },
            {
                "name": "opening_hook",
                "description": f"开头可学习：{opening[:60]}",
                "confidence": 0.74,
            },
            {
                "name": "structure",
                "description": self._structure_summary(middle, cta),
                "confidence": 0.70,
            },
        ]
        if turning_point:
            techniques.append(
                {
                    "name": "turning_point",
                    "description": f"转折方式可学习：{turning_point[:60]}",
                    "confidence": 0.66,
                }
            )

        confidence = 0.58
        if case.quality_score:
            confidence += min(0.18, case.quality_score / 100)
        if assistant and (assistant.style_profile or assistant.target_audience):
            confidence += 0.04
        if expert and (expert.style_profile or expert.structure_rules):
            confidence += 0.04

        return CaseInsightDraft(
            summary=case.content[:160],
            techniques=techniques,
            tone_tags=tone_tags,
            structure={
                "title_pattern": title_pattern,
                "opening": opening,
                "middle": middle,
                "turning_point": turning_point,
                "cta": cta,
            },
            risks=risks,
            memory_content="\n".join(dimensions),
            memory_type="expert_style" if case.memory_scope == "expert" else "assistant_style",
            confidence=min(round(confidence, 2), 0.86),
            metadata={
                "training_dimensions": {
                    "title_pattern": title_pattern,
                    "opening": opening,
                    "middle": middle,
                    "turning_point": turning_point,
                    "cta": cta,
                    "tone_tags": tone_tags,
                    "risks": risks,
                },
                "assistant_profile_used": bool(assistant),
                "expert_profile_used": bool(expert),
            },
        )

    def _training_dimensions(
        self,
        *,
        case: WritingCase,
        assistant: WritingAssistant | None,
        expert: WritingExpert | None,
        title_pattern: str,
        opening: str,
        middle: list[str],
        turning_point: str,
        cta: str,
        tone_tags: list[str],
        risks: list[str],
    ) -> list[str]:
        scope_label = {
            "global": "全局",
            "assistant": "助手级",
            "expert": "专家级",
        }.get(case.memory_scope, case.memory_scope)
        tag_text = ", ".join(case.script_tags) or "未标注"
        lines = [
            f"{scope_label}案例训练：平台={case.platform}；标签={tag_text}。",
            f"标题套路：{title_pattern}",
            f"开头方式：优先学习“{opening[:80]}”这种进入主题的方式。",
            f"正文结构：{self._structure_summary(middle, cta)}",
            f"情绪风格：{', '.join(tone_tags)}。",
        ]
        if turning_point:
            lines.append(f"转折方法：可参考“{turning_point[:80]}”的冲突或反差表达。")
        if cta:
            lines.append(f"结尾引导：可参考“{cta[:80]}”的行动引导方式。")
        if assistant:
            lines.append(
                "助手画像约束："
                f"{assistant.style_profile or '未设置风格'}；目标读者："
                f"{assistant.target_audience or '未设置'}。"
            )
        if expert:
            lines.append(
                "专家画像约束："
                f"{expert.style_profile or '未设置风格'}；结构规则："
                f"{', '.join(expert.structure_rules) or '未设置'}。"
            )
        if risks:
            lines.append(f"禁忌点：{'; '.join(risks)}")
        lines.append("只复用写法、结构和风格，不复刻原文具体表达。")
        return lines

    def _title_pattern(self, title: str) -> str:
        clean_title = title.strip()
        if not clean_title:
            return "标题需清楚说明主题和阅读理由。"
        if any(mark in clean_title for mark in ("?", "？")):
            return "标题用问题制造悬念，但正文必须给出明确回应。"
        if any(word in clean_title for word in ("真相", "内幕", "爆", "反转")):
            return "标题突出爆点或反转，但不能编造未证实事实。"
        if any(word in clean_title for word in ("避坑", "清单", "攻略", "方法")):
            return "标题突出可操作收益，让读者知道读完能得到什么。"
        return f"标题围绕“{clean_title[:40]}”建立清晰主题和点击理由。"

    def _structure_summary(self, middle: list[str], cta: str) -> str:
        if middle:
            core = " -> ".join(item[:24] for item in middle[:3])
        else:
            core = "围绕核心卖点或观点展开 2-3 段"
        if cta:
            return f"开头钩子 -> {core} -> 自然行动引导"
        return f"开头钩子 -> {core} -> 总结观点或情绪落点"

    def _turning_point(self, sentences: list[str]) -> str:
        markers = ("但是", "但", "没想到", "真正", "反而", "问题是", "关键是", "直到")
        return next(
            (sentence for sentence in sentences if any(mark in sentence for mark in markers)),
            "",
        )

    def _tone_tags(self, content: str) -> list[str]:
        mapping = {
            "strong_hook": ("爆", "内幕", "真相", "反转", "争议"),
            "emotional": ("遗憾", "告别", "关系", "选择", "心疼", "共鸣"),
            "horror": ("害怕", "走廊", "门", "黑", "尖叫", "恐怖"),
            "light": ("笑", "轻松", "朋友", "欢乐", "整活"),
            "analysis": ("观点", "判断", "原因", "影响", "数据"),
            "conversion": ("预约", "组队", "私信", "到店", "下单"),
        }
        tags = [tag for tag, words in mapping.items() if any(word in content for word in words)]
        return tags or ["general"]

    def _risks(self, content: str) -> list[str]:
        risks = ["只复用结构和表达策略，不复刻原文。"]
        if any(word in content for word in ("凶手", "真相", "结局", "剧透")):
            risks.append("案例可能包含关键剧情或剧透，生成时必须避开核心真相。")
        if any(word in content for word in ("网传", "爆料", "疑似", "内幕", "私生活")):
            risks.append("涉及八卦或爆料时，必须区分公开信息、传闻和观点，不得编造事实。")
        return risks

    def _looks_like_cta(self, sentence: str) -> bool:
        return any(
            word in sentence
            for word in ("预约", "组队", "来", "私信", "一起", "评论", "关注", "下单", "到店")
        )
