from app.agents.reviewer import ReviewerAgent


def test_blocks_exact_spoiler_material() -> None:
    result = ReviewerAgent().review("最后发现店长就是凶手", ["店长就是凶手"])

    assert not result.passed
    assert result.issues[0].type == "spoiler_risk"


def test_blocks_prohibited_claim() -> None:
    result = ReviewerAgent().review("这是全网第一的情感本", [])

    assert not result.passed
    assert result.issues[0].type == "prohibited_claim"


def test_passes_safe_content() -> None:
    assert ReviewerAgent().review("今晚，要不要一起走进童话镇？", []).passed

