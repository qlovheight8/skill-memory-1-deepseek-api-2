from pydantic import BaseModel, Field


class RoutingRules(BaseModel):
    script_tags: list[str] = Field(default_factory=list)
    user_keywords: list[str] = Field(default_factory=list)
    priority: int = 0


class StyleRules(BaseModel):
    tone: list[str] = Field(default_factory=list)
    preferred_structures: list[str] = Field(default_factory=list)
    avoid: list[str] = Field(default_factory=list)


class ExpertDefinition(BaseModel):
    id: str
    version: str
    name: str
    status: str = "active"
    description: str
    routing: RoutingRules
    style: StyleRules
    allowed_skills: list[str] = Field(default_factory=list)


class ExpertSelection(BaseModel):
    expert: ExpertDefinition
    reason: str
    score: int

