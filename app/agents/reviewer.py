from pydantic import BaseModel, Field


class ReviewIssue(BaseModel):
    type: str
    severity: str
    description: str


class ReviewResult(BaseModel):
    passed: bool
    issues: list[ReviewIssue] = Field(default_factory=list)


class ReviewerAgent:
    prohibited_phrases = ("全网第一", "百分百好评", "绝对不踩雷")

    def review(self, content: str, spoiler_materials: list[str]) -> ReviewResult:
        issues: list[ReviewIssue] = []
        for phrase in self.prohibited_phrases:
            if phrase in content:
                issues.append(
                    ReviewIssue(
                        type="prohibited_claim",
                        severity="medium",
                        description=f"包含禁止夸张表达：{phrase}",
                    )
                )
        for spoiler in spoiler_materials:
            normalized = spoiler.strip()
            if normalized and normalized in content:
                issues.append(
                    ReviewIssue(
                        type="spoiler_risk",
                        severity="high",
                        description="文案直接包含已标记的剧透资料",
                    )
                )
        return ReviewResult(passed=not issues, issues=issues)

