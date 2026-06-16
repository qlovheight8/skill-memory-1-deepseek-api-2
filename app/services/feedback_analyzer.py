from difflib import SequenceMatcher


class FeedbackPreference:
    def __init__(
        self,
        *,
        content: str,
        confidence: float,
        metadata: dict[str, object],
    ) -> None:
        self.content = content
        self.confidence = confidence
        self.metadata = metadata


class FeedbackAnalyzer:
    def analyze(
        self,
        *,
        original_content: str,
        edited_content: str | None,
        rating: str,
        reason_tags: list[str],
    ) -> FeedbackPreference | None:
        if not edited_content or edited_content.strip() == original_content.strip():
            return None
        similarity = SequenceMatcher(None, original_content, edited_content).ratio()
        original_len = len(original_content)
        edited_len = len(edited_content)
        signals: list[str] = []
        if edited_len < original_len * 0.85:
            signals.append("用户倾向更短、更克制的表达")
        if edited_len > original_len * 1.15:
            signals.append("用户倾向补充更多解释和场景细节")
        if "太夸张" in reason_tags or "语气不符" in reason_tags:
            signals.append("用户对夸张或不贴合店铺口吻的表达敏感")
        if "开头好" in reason_tags:
            signals.append("用户认可当前开头方向")
        if not signals:
            signals.append("用户对文案做了人工改写，需作为候选偏好观察")
        return FeedbackPreference(
            content="；".join(signals),
            confidence=0.35 if rating != "bad" else 0.25,
            metadata={
                "rating": rating,
                "reason_tags": reason_tags,
                "similarity": round(similarity, 4),
                "original_length": original_len,
                "edited_length": edited_len,
            },
        )

