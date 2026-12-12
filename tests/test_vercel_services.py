import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_vercel_config():
    return json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))


def test_vercel_services_match_the_python_and_react_projects():
    services = load_vercel_config()["services"]

    assert services["app"]["root"] == "."
    assert services["app"]["framework"] == "flask"
    assert services["app"]["entrypoint"] == "index:app"
    assert services["frontend"]["root"] == "frontend"
    assert services["frontend"]["framework"] == "vite"
    assert services["frontend"]["outputDirectory"] == "dist"


def test_api_is_routed_to_flask_before_the_frontend_fallback():
    rewrites = load_vercel_config()["rewrites"]

    assert rewrites == [
        {"source": "/api/(.*)", "destination": {"service": "app"}},
        {"source": "/(.*)", "destination": {"service": "frontend"}},
    ]


def test_static_frontend_uses_shared_api_path_without_service_bindings():
    source = (ROOT / "frontend" / "src" / "App.jsx").read_text(encoding="utf-8")
    services = load_vercel_config()["services"]

    assert "fetch(path" in source
    assert "'/api/events'" in source
    assert all("bindings" not in service for service in services.values())
