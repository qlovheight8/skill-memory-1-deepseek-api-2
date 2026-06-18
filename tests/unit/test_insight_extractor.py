from app.database.models.assistant import WritingAssistant, WritingExpert
from app.database.models.growth import WritingCase
from app.services.feedback_analyzer import FeedbackAnalyzer
from app.services.insight_extractor import CaseInsightExtractor


def test_extracts_multi_dimension_case_training_memory() -> None:
    assistant = WritingAssistant(
        name="小红书种草助手",
        platform="xiaohongshu",
        style_profile="真实体验感强，标题有购买理由",
        target_audience="想快速做消费决策的读者",
    )
    expert = WritingExpert(
        assistant_id=1,
        name="真实体验种草专家",
        expert_type="seeding",
        style_profile="先讲痛点，再讲体验，最后给选择建议",
        structure_rules=["痛点开头", "体验细节", "购买建议"],
    )
    case = WritingCase(
        title="这款小家电真的值得买吗？",
        content="先说结论，这款小家电适合租房党。但是如果你家空间很小，要先看尺寸。真实体验是清洁方便，最后建议按预算选择。",
        platform="xiaohongshu",
        script_tags=["种草", "体验"],
        source_type="manual",
        quality_score=9,
        memory_scope="expert",
    )

    draft = CaseInsightExtractor().extract(case, assistant=assistant, expert=expert)

    assert draft.memory_type == "title_pattern"
    assert draft.confidence > 0.7
    assert draft.techniques
    assert {item.dimension for item in draft.memory_drafts} >= {
        "title_pattern",
        "opening_hook",
        "body_structure",
        "tone_style",
    }
    assert "标题策略" in draft.memory_content
    assert "开头策略" in draft.memory_content
    assert "专家画像" not in draft.memory_content
    assert draft.metadata["assistant_profile_used"] is True
    assert draft.metadata["expert_profile_used"] is True


def test_feedback_diff_becomes_low_confidence_candidate_preference() -> None:
    result = FeedbackAnalyzer().analyze(
        original_content="这是一段很长很长而且全网第一的夸张文案",
        edited_content="这是一段更克制的文案",
        rating="good",
        reason_tags=["语气不符"],
    )

    assert result is not None
    assert result.confidence < 0.6
    assert "更短、更克制" in result.content


def test_feedback_analyzer_creates_specific_memory_from_tags_comment_and_profiles() -> None:
    result = FeedbackAnalyzer().analyze(
        original_content="这是一篇普通文章，内容比较散。",
        edited_content="先给明确结论：AI 写作正在改变本地生活。再用案例和数据解释原因。",
        rating="good",
        reason_tags=["观点强", "结构清晰"],
        comment="以后开头先下判断，别绕太久。",
        assistant_profile="今日头条助手；信息流；观点鲜明",
        expert_profile="热点评论专家；先结论再背景",
    )

    assert result is not None
    assert "明确" in result.content
    assert "层次" in result.content
    assert "以后开头先下判断" in result.content
    assert "适用助手画像" not in result.content
    assert result.metadata["assistant_profile"] is not None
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
    assert "标题不能缺少信息量" in result.content
    assert "不要缺少必要事实" in result.content
    assert result.confidence < 0.5
