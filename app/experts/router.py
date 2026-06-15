from app.experts.loader import load_experts
from app.experts.schema import ExpertDefinition, ExpertSelection


def select_expert(
    script_tags: list[str],
    instruction: str | None = None,
    requested_expert_id: str | None = None,
) -> ExpertSelection:
    experts = load_experts()
    if requested_expert_id:
        expert = experts.get(requested_expert_id)
        if not expert:
            raise ValueError(f"Expert not found: {requested_expert_id}")
        return ExpertSelection(expert=expert, reason="用户指定专家", score=10_000)

    normalized_tags = {tag.lower() for tag in script_tags}
    instruction_text = (instruction or "").lower()
    scored: list[tuple[int, ExpertDefinition, list[str]]] = []
    for expert in experts.values():
        if expert.id == "general":
            continue
        reasons: list[str] = []
        tag_matches = [tag for tag in expert.routing.script_tags if tag.lower() in normalized_tags]
        keyword_matches = [
            word for word in expert.routing.user_keywords if word.lower() in instruction_text
        ]
        if tag_matches:
            reasons.append(f"匹配剧本标签：{', '.join(tag_matches)}")
        if keyword_matches:
            reasons.append(f"匹配用户要求：{', '.join(keyword_matches)}")
        score = len(tag_matches) * 100 + len(keyword_matches) * 50 + expert.routing.priority
        scored.append((score, expert, reasons))

    score, expert, reasons = max(scored, key=lambda item: item[0])
    if not reasons:
        general = experts["general"]
        return ExpertSelection(expert=general, reason="未识别明确类型，使用通用专家", score=0)
    return ExpertSelection(expert=expert, reason="；".join(reasons), score=score)

