import pytest

from app.experts.router import select_expert


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        (["情感", "沉浸"], "emotion"),
        (["恐怖"], "horror"),
        (["欢乐"], "comedy"),
        (["推理", "机制"], "reasoning"),
        (["未知类型"], "general"),
    ],
)
def test_routes_script_tags_to_expected_expert(tags: list[str], expected: str) -> None:
    assert select_expert(tags).expert.id == expected


def test_requested_expert_overrides_routing() -> None:
    selection = select_expert(["恐怖"], requested_expert_id="comedy")

    assert selection.expert.id == "comedy"
    assert selection.reason == "用户指定专家"

