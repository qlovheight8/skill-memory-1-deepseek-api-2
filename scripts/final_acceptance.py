import argparse
import asyncio
import json
from dataclasses import dataclass
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

from app.api.main import app
from app.config import get_settings
from app.database.session import get_engine
from app.llm.deepseek import DeepSeekGateway
from app.llm.schemas import ChatMessage
from app.services.search_service import get_search_provider
from app.version import __version__


@dataclass
class Check:
    name: str
    passed: bool
    detail: Any


REQUIRED_TABLES = {
    "scripts",
    "script_materials",
    "generation_tasks",
    "generated_contents",
    "content_feedback",
    "writing_cases",
    "case_insights",
    "memory_items",
    "memory_evidences",
    "memory_events",
    "search_results",
    "retrieval_documents",
    "generation_sources",
    "style_signals",
    "writing_assistants",
    "writing_experts",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Final delivery acceptance checks.")
    parser.add_argument(
        "--live-external",
        action="store_true",
        help="Also test DeepSeek and configured web search provider. This may consume API quota.",
    )
    args = parser.parse_args()
    checks = run_local_checks()
    if args.live_external:
        checks.extend(asyncio.run(run_external_checks()))

    passed = all(item.passed for item in checks)
    print(
        json.dumps(
            {
                "version": __version__,
                "passed": passed,
                "checks": [item.__dict__ for item in checks],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if not passed:
        raise SystemExit(1)


def run_local_checks() -> list[Check]:
    checks: list[Check] = []
    settings = get_settings()
    engine = get_engine()
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        checks.append(Check("database_connection", True, "ok"))
    except Exception as exc:
        checks.append(Check("database_connection", False, type(exc).__name__))
        return checks

    tables = set(inspect(engine).get_table_names())
    missing_tables = sorted(REQUIRED_TABLES - tables)
    checks.append(Check("required_tables", not missing_tables, {"missing": missing_tables}))

    with TestClient(app) as client:
        headers = _auth_headers(settings)
        live = client.get("/health/live")
        ready = client.get("/health/ready")
        dashboard = client.get("/api/v1/admin/dashboard", headers=headers)
        experts = client.get("/api/v1/admin/experts", headers=headers)
        assistants = client.get("/api/v1/assistants", headers=headers)
        writing_experts = client.get("/api/v1/experts", headers=headers)
        route_preview = client.post(
            "/api/v1/admin/experts/route-preview",
            json={"requested_expert_id": "comedy"},
            headers=headers,
        )
    checks.append(Check("health_live", live.status_code == 200, live.status_code))
    checks.append(Check("health_ready", ready.status_code == 200, ready.status_code))
    checks.append(Check("admin_dashboard", dashboard.status_code == 200, dashboard.status_code))
    checks.append(Check("admin_experts", experts.status_code == 200, experts.status_code))
    checks.append(Check("assistants_api", assistants.status_code == 200, assistants.status_code))
    checks.append(
        Check(
            "writing_experts_api",
            writing_experts.status_code == 200,
            writing_experts.status_code,
        )
    )
    checks.append(
        Check(
            "expert_route_preview",
            route_preview.status_code == 200
            and route_preview.json()["selected_expert"]["id"] == "comedy",
            route_preview.status_code,
        )
    )
    checks.append(Check("deepseek_key_configured", bool(settings.deepseek_api_key), "configured"))
    checks.append(
        Check(
            "web_search_provider_configured",
            settings.web_search_provider != "disabled",
            settings.web_search_provider,
        )
    )
    checks.append(
        Check(
            "api_key_protection_ready",
            bool(settings.app_api_key) or settings.app_env.lower() != "production",
            "configured" if settings.app_api_key else f"not required in {settings.app_env}",
        )
    )
    return checks


def _auth_headers(settings: Any) -> dict[str, str]:
    if not settings.app_api_key:
        return {}
    return {"X-API-Key": settings.app_api_key}


async def run_external_checks() -> list[Check]:
    checks: list[Check] = []
    settings = get_settings()
    if settings.deepseek_api_key:
        try:
            result = await DeepSeekGateway(settings).chat(
                [ChatMessage(role="user", content="Reply with OK only.")]
            )
            checks.append(Check("deepseek_live", bool(result.content.strip()), "ok"))
        except Exception as exc:
            checks.append(Check("deepseek_live", False, type(exc).__name__))
    else:
        checks.append(Check("deepseek_live", False, "missing_api_key"))

    provider = get_search_provider(settings)
    try:
        results = provider.search("剧本杀", 1)
        checks.append(
            Check(
                "web_search_live",
                provider.name == "disabled" or bool(results),
                {"provider": provider.name, "result_count": len(results)},
            )
        )
    except Exception as exc:
        checks.append(
            Check(
                "web_search_live",
                False,
                {"provider": provider.name, "error": type(exc).__name__},
            )
        )
    return checks


if __name__ == "__main__":
    main()
