DIMENSION_KEYWORDS = {
    "title_pattern": ["title", "标题", "题目", "钩子", "爆点"],
    "opening_hook": ["opening", "开头", "开场", "前三秒", "第一句"],
    "body_structure": ["structure", "结构", "段落", "递进", "正文"],
    "tone_style": ["tone", "语气", "情绪", "氛围", "克制", "夸张"],
    "turning_point": ["turning", "转折", "反转", "冲突", "反差"],
    "cta_style": ["cta", "结尾", "评论", "互动", "转化", "引导"],
    "risk_rule": ["risk", "禁忌", "避免", "不要", "不能", "剧透", "事实"],
}


def memory_dimension(
    memory_type: str,
    metadata: dict[str, object],
    content: str = "",
) -> str:
    value = metadata.get("dimension")
    if isinstance(value, str) and value:
        return value
    if memory_type in DIMENSION_KEYWORDS:
        return memory_type
    lowered = content.lower()
    for dimension, keywords in DIMENSION_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return dimension
    return "general_style"


def memory_quality_score(
    *,
    content: str,
    confidence: float,
    evidence_count: int,
    memory_type: str,
    metadata: dict[str, object],
) -> tuple[int, list[str]]:
    score = 20
    notes: list[str] = []
    stripped = content.strip()
    if len(stripped) >= 24:
        score += 15
    else:
        notes.append("内容偏短，建议补成可执行规则。")
    if len(stripped) >= 80:
        score += 10
    if evidence_count >= 2:
        score += 15
    else:
        notes.append("证据数较少，批准前建议人工确认。")
    if confidence >= 0.6:
        score += 10
    dimension = memory_dimension(memory_type, metadata, content)
    if dimension != "general_style":
        score += 15
    else:
        notes.append("缺少明确的写作维度。")
    if any(
        keyword in stripped
        for keyword in ("应该", "优先", "避免", "不要", "先", "再", "最后", "使用", "突出", "控制")
    ):
        score += 10
    else:
        notes.append("表达较泛，建议改成可执行写作规则。")
    if any(keyword in stripped for keyword in ("更好", "更自然", "用户倾向")):
        score -= 10
        notes.append("存在泛化倾向，容易让风格变窄或同质化。")
    return max(0, min(100, score)), notes
