import re

PLATFORM_ALIASES = {
    "douyin": {"douyin", "抖音", "短视频", "tiktok"},
    "toutiao": {"toutiao", "今日头条", "头条"},
    "baijiahao": {"baijiahao", "百家号", "百度百家号"},
    "wechat": {"wechat", "公众号", "微信公众号"},
    "script_kill": {"script_kill", "剧本杀", "剧本杀文案"},
    "xiaohongshu": {"xiaohongshu", "小红书", "小红书种草"},
}

EXPERT_TYPE_ALIASES = {
    "horror": {"horror", "恐怖", "惊悚", "恐怖类"},
    "emotional": {"emotional", "emotion", "情感", "情感类"},
    "comedy": {"comedy", "搞笑", "幽默", "喜剧"},
    "gossip": {"gossip", "八卦", "娱乐八卦"},
    "news_commentary": {"news_commentary", "新闻", "热点", "评论"},
    "seeding": {"seeding", "种草", "带货", "推荐"},
    "general": {"general", "通用", "默认"},
}


def normalize_platform(value: str) -> str:
    return _normalize(value, PLATFORM_ALIASES)


def normalize_expert_type(value: str) -> str:
    return _normalize(value, EXPERT_TYPE_ALIASES)


def _normalize(value: str, aliases: dict[str, set[str]]) -> str:
    stripped = value.strip()
    lowered = stripped.lower()
    for normalized, options in aliases.items():
        if lowered in {option.lower() for option in options}:
            return normalized
    return re.sub(r"[^a-z0-9_\u4e00-\u9fff]+", "_", lowered).strip("_") or "custom"
