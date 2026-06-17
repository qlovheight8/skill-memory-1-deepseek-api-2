from app.database.models.growth import WritingCase
from app.services.feedback_analyzer import FeedbackAnalyzer
from app.services.insight_extractor import CaseInsightExtractor


def test_extracts_case_insight_and_candidate_memory_text() -> None:
    case = WritingCase(
        title="优秀案例",
        content="如果有一天你必须和过去告别，你会怎么选？适合情感沉浸玩家。今晚一起组队。",
        platform="douyin",
        script_tags=["情感"],
        source_type="manual",
        quality_score=9,
    )

    draft = CaseInsightExtractor().extract(case)

    assert draft.memory_type == "platform_rule"
    assert draft.confidence > 0.7
    assert draft.techniques
    assert "情感" in draft.memory_content


def test_feedback_diff_becomes_low_confidence_candidate_preference() -> None:
    result = FeedbackAnalyzer().analyze(
        original_content="这是一段很长很长而且全网第一的夸张文案",
        edited_content="这是一段更克制的文案",
        rating="good",
        reason_tags=["语气不符"],
    )

    assert result is not None
    assert result.confidence < 0.6
    assert "夸张" in result.content


def test_feedback_analyzer_creates_specific_memory_from_tags_and_comment() -> None:
    result = FeedbackAnalyzer().analyze(
        original_content="这是一篇普通文章，内容比较散。",
        edited_content="先给明确结论：AI写作正在改变本地生活。再用案例和数据解释原因。",
        rating="good",
        reason_tags=["观点强", "结构清晰"],
        comment="以后开头先下判断，别绕太久。",
    )

    assert result is not None
    assert "明确观点" in result.content
    assert "层次清楚" in result.content
    assert "以后开头先下判断" in result.content
    assert result.confidence > 0.5


def test_bad_feedback_without_edit_stays_low_but_not_constant_when_tags_exist() -> None:
    result = FeedbackAnalyzer().analyze(
        original_content="这是一篇测试文章。",
        edited_content=None,
        rating="bad",
        reason_tags=["标题弱", "信息少"],
        comment=None,
    )

    assert result is not None
    assert "标题更有信息量" in result.content
    assert "补充更多事实" in result.content
    assert result.confidence == 0.33
