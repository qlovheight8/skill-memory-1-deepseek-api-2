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
        comment: str | None = None,
        assistant_profile: str | None = None,
        expert_profile: str | None = None,
    ) -> FeedbackPreference | None:
        edited = (edited_content or "").strip()
        original = original_content.strip()
        clean_comment = (comment or "").strip()
        if not edited and not reason_tags and not clean_comment:
            return None

        similarity = SequenceMatcher(None, original, edited).ratio() if edited else 0.0
        signals = self._build_signals(
            original_len=len(original),
            edited_len=len(edited),
            edited_content=edited,
            rating=rating,
            reason_tags=reason_tags,
            comment=clean_comment,
            assistant_profile=assistant_profile,
            expert_profile=expert_profile,
        )
        if not signals:
            return None

        return FeedbackPreference(
            content="；".join(signals),
            confidence=self._confidence(
                rating=rating,
                reason_tags=reason_tags,
                edited_content=edited,
                comment=clean_comment,
                similarity=similarity,
            ),
            metadata={
                "rating": rating,
                "reason_tags": reason_tags,
                "comment": clean_comment or None,
                "similarity": round(similarity, 4),
                "original_length": len(original),
                "edited_length": len(edited),
                "signal_count": len(signals),
                "assistant_profile_used": bool(assistant_profile),
                "expert_profile_used": bool(expert_profile),
            },
        )

    def _build_signals(
        self,
        *,
        original_len: int,
        edited_len: int,
        edited_content: str,
        rating: str,
        reason_tags: list[str],
        comment: str,
        assistant_profile: str | None,
        expert_profile: str | None,
    ) -> list[str]:
        signals: list[str] = []
        if edited_content:
            if edited_len < original_len * 0.85:
                signals.append("用户倾向更短、更克制的表达。")
            if edited_len > original_len * 1.15:
                signals.append("用户倾向补充更多解释、背景或细节。")
            if self._contains_any(edited_content, ("观点", "判断", "结论", "态度")):
                signals.append("用户偏好开头更快给出明确观点和判断。")
            if self._contains_any(edited_content, ("数据", "事实", "案例", "来源", "证据")):
                signals.append("用户偏好用事实、数据或案例增强可信度。")
            if self._contains_any(edited_content, ("口语", "自然", "像人说话", "别太书面")):
                signals.append("用户偏好更自然、更口语化的表达。")
            if self._contains_any(edited_content, ("情绪", "共鸣", "代入", "戳心")):
                signals.append("用户偏好加强情绪共鸣和读者代入。")
            if self._contains_any(edited_content, ("爆点", "反转", "内幕", "悬念")):
                signals.append("用户偏好更强的爆点、反转或悬念设计。")
            if self._contains_any(edited_content, ("卖点", "预约", "组队", "到店")):
                signals.append("用户偏好更清晰的卖点和行动引导。")
            if "\n" in edited_content and edited_content.count("\n") >= 2:
                signals.append("用户偏好更清晰的分段结构。")

        signals.extend(self._signals_from_tags(reason_tags, rating))
        if comment:
            signals.append(f"用户明确反馈：{comment[:120]}")
        if assistant_profile:
            signals.append(f"适用助手画像：{assistant_profile[:120]}")
        if expert_profile:
            signals.append(f"适用专家画像：{expert_profile[:120]}")
        return self._dedupe(signals)

    def _signals_from_tags(self, reason_tags: list[str], rating: str) -> list[str]:
        positive = rating == "good"
        mapping = {
            "开头好": "用户认可当前开头方式，后续可延续类似开场。",
            "观点强": "用户偏好观点鲜明、判断明确的表达。",
            "标题好": "用户认可更有点击理由但不过度夸张的标题。",
            "结构清晰": "用户偏好层次清楚、段落分明的结构。",
            "有共鸣": "用户偏好能引发情绪共鸣的表达。",
            "爆点强": "用户认可强爆点、强悬念或强反转的表达。",
            "卖点清楚": "用户认可卖点明确、转化路径清晰的表达。",
            "太长": "用户不喜欢冗长表达，后续应压缩篇幅。",
            "语气不符": "用户对夸张或不贴合品牌口吻的表达敏感。",
            "太夸张": "用户对夸张或过度承诺的表达敏感。",
            "像广告": "用户不喜欢硬广感，后续应更像自然分享或评论。",
            "标题弱": "用户希望标题更有信息量和点击理由。",
            "信息少": "用户希望补充更多事实、背景或细节。",
            "结构乱": "用户希望结构更清楚，减少跳跃表达。",
            "不够口语": "用户希望表达更自然、更口语化。",
            "事实错误": "用户强烈关注事实准确性，生成时要谨慎核验。",
            "剧透": "用户不接受剧透内容进入成稿。",
            "爆点弱": "用户希望提高开头和标题的爆点强度。",
            "氛围弱": "用户希望加强场景氛围、情绪张力或沉浸感。",
            "卖点不清": "用户希望明确内容卖点和读者行动理由。",
        }
        signals = [mapping[tag] for tag in reason_tags if tag in mapping]
        if not signals and reason_tags:
            direction = "认可" if positive else "不满意"
            signals.append(f"用户对这些维度{direction}：{', '.join(reason_tags[:5])}")
        return signals

    def _confidence(
        self,
        *,
        rating: str,
        reason_tags: list[str],
        edited_content: str,
        comment: str,
        similarity: float,
    ) -> float:
        base = {"good": 0.42, "neutral": 0.34, "bad": 0.30}.get(rating, 0.30)
        if reason_tags:
            base += min(0.12, len(reason_tags) * 0.04)
        if edited_content:
            base += 0.05
        if comment:
            base += 0.04
        if edited_content and 0.35 <= similarity <= 0.9:
            base += 0.04
        if rating == "bad" and not edited_content:
            base -= 0.05
        return round(max(0.2, min(base, 0.65)), 2)

    def _contains_any(self, value: str, keywords: tuple[str, ...]) -> bool:
        return any(keyword in value for keyword in keywords)

    def _dedupe(self, values: list[str]) -> list[str]:
        result: list[str] = []
        for value in values:
            if value not in result:
                result.append(value)
        return result
