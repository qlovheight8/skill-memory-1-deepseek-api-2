from app.config import Settings


def test_api_key_is_not_exposed_in_settings_repr() -> None:
    settings = Settings(deepseek_api_key="secret-value")

    assert "secret-value" not in repr(settings)

