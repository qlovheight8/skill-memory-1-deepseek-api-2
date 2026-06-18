from difflib import SequenceMatcher


class FeedbackPreference:
    def __init__(
        self,
        *,
        dimension: str,
        content: str,
        confidence: float,
        metadata: dict[str, object],
    ) -> None:
        self.dimension = dimension
        self.content = content
        self.confidence = confidence
        self.metadata = metadata


class FeedbackAnalyzer:
    def analyze_dimensions(
        self,
        *,
        original_content: str,
        edited_content: str | None,
        rating: str,
        reason_tags: list[str],
        comment: str | None = None,
        assistant_profile: str | None = None,
        expert_profile: str | None = None,
    ) -> list[FeedbackPreference]:
        edited = (edited_content or "").strip()
        original = original_content.strip()
        clean_comment = (comment or "").strip()
        if not edited and not reason_tags and not clean_comment:
            return []

        similarity = SequenceMatcher(None, original, edited).ratio() if edited else 0.0
        signals: list[tuple[str, str]] = []
        if edited:
            signals.extend(self._edited_signals(original, edited))
        signals.extend(self._tag_signals(reason_tags, rating))
        if clean_comment:
            signals.append(
                (
                    "explicit_feedback",
                    (
                        f"避免规则：{clean_comment[:160]}"
                        if rating == "bad" and not edited
                        else f"人工反馈规则：{clean_comment[:160]}"
                    ),
                )
            )
        signals = self._dedupe(signals)

        base_metadata: dict[str, object] = {
            "rating": rating,
            "reason_tags": reason_tags,
            "comment": clean_comment or None,
            "similarity": round(similarity, 4),
            "original_length": len(original),
            "edited_length": len(edited),
            "assistant_profile": assistant_profile,
            "expert_profile": expert_profile,
        }
        return [
            FeedbackPreference(
                dimension=dimension,
                content=content,
                confidence=self._confidence(
                    rating=rating,
                    has_edit=bool(edited),
                    has_comment=bool(clean_comment),
                    tag_count=len(reason_tags),
                    similarity=similarity,
                ),
                metadata={**base_metadata, "dimension": dimension},
            )
            for dimension, content in signals
        ]

    def analyze(
        self,
        *,
        original_content: str,
        edited_content: str | None,
        rating: str,
        reason_tags: list[str],
        comment: str | None = None,
        assistant_profile: str | None = None,
        expert_profile: str | None = None,
    ) -> FeedbackPreference | None:
        preferences = self.analyze_dimensions(
            original_content=original_content,
            edited_content=edited_content,
            rating=rating,
            reason_tags=reason_tags,
            comment=comment,
            assistant_profile=assistant_profile,
            expert_profile=expert_profile,
        )
        if not preferences:
            return None
        return FeedbackPreference(
            dimension="combined",
            content="；".join(item.content for item in preferences),
            confidence=max(item.confidence for item in preferences),
            metadata={
                **preferences[0].metadata,
                "dimensions": [item.dimension for item in preferences],
                "signal_count": len(preferences),
            },
        )

    def _edited_signals(self, original: str, edited: str) -> list[tuple[str, str]]:
        signals: list[tuple[str, str]] = []
        if len(edited) < len(original) * 0.85:
            signals.append(("length_rule", "篇幅规则：压缩冗余解释，表达更短、更克制。"))
        elif len(edited) > len(original) * 1.15:
            signals.append(("length_rule", "篇幅规则：补充必要背景、解释或具体细节。"))

        first_sentence = self._first_sentence(edited)
        if self._contains_any(first_sentence, ("观点", "判断", "结论", "态度", "真正", "关键")):
            signals.append(("opening_hook", "开头策略：更快给出明确观点、判断或结论。"))
        if self._contains_any(edited, ("数据", "事实", "案例", "来源", "证据", "公开资料")):
            signals.append(("evidence_rule", "事实规则：使用事实、数据、案例或来源增强可信度。"))
        if self._contains_any(edited, ("口语", "自然", "像人说话", "别太书面")):
            signals.append(("tone_style", "语气规则：表达更自然、更口语化，减少书面腔。"))
        if self._contains_any(edited, ("情绪", "共鸣", "代入", "戳心")):
            signals.append(("tone_style", "情绪规则：加强情绪共鸣和读者代入，但避免煽情过度。"))
        if self._contains_any(edited, ("爆点", "反转", "内幕", "悬念")):
            signals.append(("turning_point", "转折策略：增强爆点、反转或悬念，同时遵守事实边界。"))
        if self._contains_any(edited, ("卖点", "预约", "组队", "到店", "评论", "关注")):
            signals.append(("cta_style", "结尾策略：明确卖点或读者行动理由，使用自然行动引导。"))
        if edited.count("\n") >= 2:
            signals.append(("body_structure", "正文结构：使用清晰分段，减少跳跃和大段堆叠。"))
        return signals

    def _tag_signals(self, reason_tags: list[str], rating: str) -> list[tuple[str, str]]:
        positive = {
            "开头好": ("opening_hook", "开头策略：延续当前开场逻辑，但不要复刻原句。"),
            "观点强": ("opening_hook", "开头策略：观点鲜明，尽快给出明确判断。"),
            "标题好": ("title_pattern", "标题策略：保留清晰点击理由，避免过度夸张。"),
            "结构清晰": ("body_structure", "正文结构：层次清楚、段落分明。"),
            "有共鸣": ("tone_style", "情绪规则：使用能引发共鸣的表达，保持自然。"),
            "爆点强": ("turning_point", "转折策略：使用强爆点、悬念或反差推进。"),
            "卖点清晰": ("cta_style", "结尾策略：卖点明确，行动路径清晰。"),
        }
        negative = {
            "太长": ("length_rule", "避免规则：不要冗长，压缩重复解释和无效铺垫。"),
            "语气不符": ("tone_style", "避免规则：不要使用与助手或专家画像不一致的语气。"),
            "太夸张": ("risk_rule", "避免规则：不要夸张或作出无法证实的承诺。"),
            "像广告": ("tone_style", "避免规则：不要使用生硬广告腔，改为自然分享或评论。"),
            "标题弱": ("title_pattern", "避免规则：标题不能缺少信息量和点击理由。"),
            "信息少": ("evidence_rule", "避免规则：不要缺少必要事实、背景或细节。"),
            "结构乱": ("body_structure", "避免规则：不要跳跃表达，正文层次必须清楚。"),
            "不够口语": ("tone_style", "避免规则：减少书面腔，表达要自然口语化。"),
            "事实错误": ("risk_rule", "避免规则：事实未经核实不得下结论或写成确定事实。"),
            "剧透": ("risk_rule", "避免规则：不得泄露关键剧情、凶手、真相或结局。"),
            "爆点弱": ("turning_point", "避免规则：开头和标题不能缺少悬念、冲突或阅读理由。"),
            "氛围弱": ("tone_style", "避免规则：场景氛围、情绪张力或沉浸感不能过弱。"),
            "卖点不清": ("cta_style", "避免规则：卖点和读者行动理由不能含糊。"),
        }
        mapping = positive if rating == "good" else negative
        return [mapping[tag] for tag in reason_tags if tag in mapping]

    def _confidence(
        self,
        *,
        rating: str,
        has_edit: bool,
        has_comment: bool,
        tag_count: int,
        similarity: float,
    ) -> float:
        base = {"good": 0.4, "neutral": 0.34, "bad": 0.3}.get(rating, 0.3)
        base += min(0.12, tag_count * 0.04)
        if has_edit:
            base += 0.08
        if has_comment:
            base += 0.04
        if has_edit and 0.35 <= similarity <= 0.9:
            base += 0.04
        return round(max(0.2, min(base, 0.65)), 2)

    def _first_sentence(self, value: str) -> str:
        for separator in ("。", "！", "？", "\n"):
            value = value.split(separator, 1)[0]
        return value[:120]

    def _contains_any(self, value: str, keywords: tuple[str, ...]) -> bool:
        return any(keyword in value for keyword in keywords)

    def _dedupe(self, values: list[tuple[str, str]]) -> list[tuple[str, str]]:
        result: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()
        for item in values:
            if item not in seen:
                result.append(item)
                seen.add(item)
        return result
