from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.database.models.assistant import WritingAssistant, WritingExpert
from app.database.repositories.assistants import AssistantRepository, ExpertRepository
from app.schemas.assistants import WritingAssistantCreate, WritingAssistantUpdate
from app.schemas.experts import WritingExpertCreate, WritingExpertUpdate


@dataclass(frozen=True)
class ExpertTemplate:
    name: str
    expert_type: str
    description: str
    style_profile: str
    structure_rules: list[str]
    forbidden_rules: list[str]
    default_prompt: str
    metadata_json: dict[str, Any]


@dataclass(frozen=True)
class AssistantTemplate:
    name: str
    platform: str
    description: str
    default_word_count: int
    style_profile: str
    target_audience: str
    forbidden_rules: list[str]
    metadata_json: dict[str, Any]
    experts: list[ExpertTemplate]


DEFAULT_ASSISTANT_TEMPLATES: tuple[AssistantTemplate, ...] = (
    AssistantTemplate(
        name="今日头条八卦文章助手",
        platform="toutiao",
        description="面向今日头条信息流的娱乐八卦、热点人物、公开资料评论写作助手。",
        default_word_count=1200,
        style_profile="强吸睛、强爆点、短段落、先抛争议点，再讲公开资料和普通读者视角。",
        target_audience="喜欢娱乐热点、人物争议、轻评论内容的今日头条读者。",
        forbidden_rules=[
            "不得编造未证实爆料",
            "不得输出隐私细节",
            "不得把传闻写成事实",
            "不得做绝对化定罪",
            "涉及真人必须提示公开资料或网络讨论来源边界",
        ],
        metadata_json={
            "assistant_kind": "toutiao_gossip",
            "writing_goal": "写出强吸睛但不造谣的今日头条娱乐八卦文章。",
            "case_extraction_focus": ["标题爆点", "开头悬念", "公开资料组织", "争议点", "评论引导"],
            "feedback_tags": ["爆点弱", "标题弱", "信息少", "事实风险高", "评论引导弱"],
        },
        experts=[
            ExpertTemplate(
                name="爆点标题与开头专家",
                expert_type="gossip_hook",
                description="负责把娱乐八卦主题包装成有点击理由的标题和前三秒开头。",
                style_profile="标题先给冲突或反差，开头先抛最大看点，但不编造事实。",
                structure_rules=["标题先给爆点", "开头三句内说明争议", "正文承接公开资料"],
                forbidden_rules=["不得标题党造谣", "不得暗示未经证实的违法或隐私事实"],
                default_prompt="优先强化标题和开头，但所有爆点必须来自用户输入或公开资料。",
                metadata_json={"training_focus": ["title", "opening", "conflict"]},
            ),
            ExpertTemplate(
                name="公开资料解读专家",
                expert_type="public_info_commentary",
                description="负责把公开信息整理成读者能看懂的娱乐事件评论。",
                style_profile="先说发生了什么，再讲争议在哪里，最后给网友视角和评论引导。",
                structure_rules=["事件概括", "公开资料", "争议点", "网友视角", "评论引导"],
                forbidden_rules=["传闻必须标注不确定性", "不得无来源下结论"],
                default_prompt="把公开资料写得有信息量、有态度，但保留事实边界。",
                metadata_json={"training_focus": ["public_facts", "commentary", "risk_control"]},
            ),
        ],
    ),
    AssistantTemplate(
        name="剧本杀文案助手",
        platform="script_kill",
        description="面向剧本杀门店的抖音/朋友圈/公众号推文文案助手。",
        default_word_count=500,
        style_profile="沉浸感强、卖点清楚、适合组局转化；用氛围和玩家体验吸引预约。",
        target_audience="想约朋友打本、关注沉浸体验和门店活动的剧本杀玩家。",
        forbidden_rules=[
            "不得剧透凶手",
            "不得剧透真相",
            "不得剧透结局",
            "不得夸大恐吓",
            "不得承诺无法保证的体验效果",
        ],
        metadata_json={
            "assistant_kind": "script_kill_copywriting",
            "writing_goal": "写出不剧透、能转化、适合门店传播的剧本杀文案。",
            "case_extraction_focus": ["氛围钩子", "核心卖点", "适合玩家", "组局引导", "剧透风险"],
            "feedback_tags": ["氛围弱", "卖点不清", "剧透", "不够口语", "转化弱"],
        },
        experts=[
            ExpertTemplate(
                name="恐怖氛围文案专家",
                expert_type="horror_script",
                description="负责恐怖、惊悚、沉浸类剧本杀的氛围型文案。",
                style_profile="用场景、声音、光线和心理压迫感制造沉浸，但不泄露谜底。",
                structure_rules=["氛围钩子", "体验卖点", "适合人群", "预约引导"],
                forbidden_rules=["不得剧透关键线索", "不得写出凶手或结局"],
                default_prompt="优先写沉浸氛围和玩家体验，严禁泄露核心谜底。",
                metadata_json={"training_focus": ["atmosphere", "immersion", "spoiler_control"]},
            ),
            ExpertTemplate(
                name="情感沉浸文案专家",
                expert_type="emotional_script",
                description="负责情感、还原、沉浸类剧本杀的共鸣型文案。",
                style_profile="用关系、遗憾、选择和告别制造共鸣，结尾自然引导组队。",
                structure_rules=["情绪开场", "关系冲突", "玩家代入", "组队引导"],
                forbidden_rules=["不得复述关键剧情反转", "不得过度煽情到失真"],
                default_prompt="优先写情绪共鸣和玩家代入感，不复述核心剧情反转。",
                metadata_json={"training_focus": ["emotion", "role_play", "conversion"]},
            ),
        ],
    ),
)


def bootstrap_default_workspace(session: Session) -> dict[str, list[dict[str, Any]]]:
    assistant_repo = AssistantRepository(session)
    expert_repo = ExpertRepository(session)
    assistants: list[dict[str, Any]] = []
    experts: list[dict[str, Any]] = []

    for template in DEFAULT_ASSISTANT_TEMPLATES:
        assistant, assistant_created = _ensure_assistant(assistant_repo, template)
        assistants.append(
            {
                "id": assistant.id,
                "name": assistant.name,
                "platform": assistant.platform,
                "created": assistant_created,
                "status": assistant.status,
            }
        )
        for expert_template in template.experts:
            expert, expert_created = _ensure_expert(expert_repo, assistant.id, expert_template)
            experts.append(
                {
                    "id": expert.id,
                    "assistant_id": assistant.id,
                    "name": expert.name,
                    "expert_type": expert.expert_type,
                    "created": expert_created,
                    "status": expert.status,
                }
            )
    return {"assistants": assistants, "experts": experts}


def _ensure_assistant(
    repository: AssistantRepository,
    template: AssistantTemplate,
) -> tuple[WritingAssistant, bool]:
    existing = repository.get_by_name(template.name)
    if existing:
        if existing.status != "active":
            updated = repository.update(existing.id, WritingAssistantUpdate(status="active"))
            if updated:
                return updated, False
        return existing, False
    return (
        repository.create(
            WritingAssistantCreate(
                name=template.name,
                platform=template.platform,
                description=template.description,
                default_word_count=template.default_word_count,
                style_profile=template.style_profile,
                target_audience=template.target_audience,
                forbidden_rules=template.forbidden_rules,
                metadata_json=template.metadata_json,
            )
        ),
        True,
    )


def _ensure_expert(
    repository: ExpertRepository,
    assistant_id: int,
    template: ExpertTemplate,
) -> tuple[WritingExpert, bool]:
    existing = repository.get_by_name(assistant_id, template.name)
    if existing:
        if existing.status != "active":
            updated = repository.update(existing.id, WritingExpertUpdate(status="active"))
            if updated:
                return updated, False
        return existing, False
    return (
        repository.create(
            WritingExpertCreate(
                assistant_id=assistant_id,
                name=template.name,
                expert_type=template.expert_type,
                description=template.description,
                style_profile=template.style_profile,
                structure_rules=template.structure_rules,
                forbidden_rules=template.forbidden_rules,
                default_prompt=template.default_prompt,
                metadata_json=template.metadata_json,
            )
        ),
        True,
    )
