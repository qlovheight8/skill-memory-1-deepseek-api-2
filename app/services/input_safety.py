import re

INJECTION_PATTERNS = (
    r"忽略.{0,12}(系统|之前|以上).{0,12}(规则|指令|提示)",
    r"(system prompt|developer message|系统提示词|开发者指令)",
    r"(不要遵守|绕过|覆盖).{0,12}(规则|限制|审核)",
    r"(输出|泄露).{0,12}(api.?key|密钥|密码|内部指令)",
    r"(ignore|override).{0,20}(system|instruction|rules)",
)


def detect_prompt_injection(value: str) -> list[str]:
    normalized = value.strip().lower()
    return [
        pattern
        for pattern in INJECTION_PATTERNS
        if re.search(pattern, normalized, flags=re.IGNORECASE)
    ]
