#!/usr/bin/env python3
"""
QA Gemini Tool v2 — Mission Control
Point d'entrée principal.
"""

import sys
import os
import argparse

CONFIG_FILE = "qa_gemini.yml"


def load_config() -> dict:
    if not os.path.exists(CONFIG_FILE):
        return {}
    try:
        import yaml
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except ImportError:
        return _parse_yaml_basic()
    except Exception as e:
        print(f"⚠️  Impossible de lire {CONFIG_FILE} : {e}")
        return {}


def _parse_yaml_basic() -> dict:
    """Lecture YAML basique sans dépendance PyYAML."""
    config = {}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            current_section = None
            for line in f:
                stripped = line.rstrip()
                if not stripped or stripped.lstrip().startswith("#"):
                    continue
                if ":" in stripped:
                    indent = len(stripped) - len(stripped.lstrip())
                    key, _, value = stripped.lstrip().partition(":")
                    value = value.strip().strip('"').strip("'")
                    if indent == 0 and not value:
                        current_section = key.strip()
                        config[current_section] = {}
                    elif indent == 0:
                        config[key.strip()] = value
                    elif current_section and value:
                        if isinstance(config.get(current_section), dict):
                            config[current_section][key.strip()] = value
    except Exception:
        pass
    return config


def _apply_config_defaults(args, config: dict):
    app_cfg = config.get("app", {}) if isinstance(config.get("app"), dict) else {}
    gemini_cfg = config.get("gemini", {}) if isinstance(config.get("gemini"), dict) else {}

    if not getattr(args, "url", None):
        args.url = app_cfg.get("url", "http://localhost:5000")
    if not getattr(args, "api_key", None) or args.api_key == "":
        args.api_key = (
            os.environ.get("GEMINI_API_KEY", "")
            or gemini_cfg.get("api_key", "")
        )
    if not getattr(args, "app_desc", None):
        args.app_desc = app_cfg.get("description", "")
    return args


def _apply_preset(args, config: dict) -> bool:
    preset_name = getattr(args, "preset", None)
    if not preset_name:
        return False

    presets = config.get("presets", {})
    if not isinstance(presets, dict) or preset_name not in presets:
        available = list(presets.keys()) if isinstance(presets, dict) else []
        print(f"❌ Preset '{preset_name}' introuvable dans {CONFIG_FILE}.")
        if available:
            print(f"   Presets disponibles : {', '.join(available)}")
        sys.exit(1)

    preset = presets[preset_name]
    if not isinstance(preset, dict):
        return False

    print(f"📦 Preset '{preset_name}' chargé")
    if preset.get("scenario"):
        args.scenario = preset["scenario"]
    if preset.get("mode"):
        args.mode = preset["mode"]
    if preset.get("app_description"):
        args.app_desc = preset["app_description"]
    return True


def main():
    config = load_config()
    app_cfg = config.get("app", {}) if isinstance(config.get("app"), dict) else {}
    dashboard_cfg = config.get("dashboard", {}) if isinstance(config.get("dashboard"), dict) else {}
    default_port = int(dashboard_cfg.get("port", 7777))

    parser = argparse.ArgumentParser(
        description="🤖 QA Gemini Tool v2 — Tests · Sécurité OWASP · Sentinelle",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Modes :
  (aucun)   Dashboard web → http://localhost:{default_port}
  web       Dashboard web avec options
  cli       Interface terminal

Exemples :
  python main.py
  python main.py web --port 8080
  python main.py cli --url http://localhost:5000
  python main.py cli --url http://localhost:5000 --mode security
  python main.py cli --url http://localhost:5000 --mode sentinel \\
      --scenario "Surveiller /api/users"
  python main.py cli --preset smoke
  python main.py cli --mode sentinel --reset-baseline --scenario "..."
  python main.py cli --url http://... --output rapport.html
  python main.py cli --url http://... --mode security --output audit.json
        """
    )

    subparsers = parser.add_subparsers(dest="cmd")

    # web
    web_p = subparsers.add_parser("web", help="Dashboard web Mission Control")
    web_p.add_argument("--port", type=int, default=default_port)
    web_p.add_argument("--no-browser", action="store_true")

    # cli
    cli_p = subparsers.add_parser("cli", help="Interface terminal")
    cli_p.add_argument("--url", default=app_cfg.get("url", ""))
    cli_p.add_argument("--api-key", dest="api_key", default="")
    cli_p.add_argument("--mode", choices=["standard", "security", "sentinel", "openapi"], default="standard")
    cli_p.add_argument("--scenario", default="")
    cli_p.add_argument("--preset", default="")
    cli_p.add_argument("--output", default="")
    cli_p.add_argument("--reset-baseline", dest="reset_baseline", action="store_true")
    cli_p.add_argument("--openapi", default="", help="URL ou chemin local de la spec OpenAPI/Swagger")

    # history
    hist_p = subparsers.add_parser("history", help="View run history")
    hist_p.add_argument("--url", default=app_cfg.get("url", ""))
    hist_p.add_argument("--mode", choices=["TESTS", "SECURITY", "SENTINEL"], default="TESTS")
    hist_p.add_argument("--days", type=int, default=30)
    hist_p.add_argument("--export", default="")

    args = parser.parse_args()

    if args.cmd is None or args.cmd == "web":
        port = getattr(args, "port", default_port)
        open_browser = not getattr(args, "no_browser", False)
        from interfaces.web_ui import launch_web
        launch_web(port=port, open_browser=open_browser)

    elif args.cmd == "cli" or args.cmd == "history":
        args = _apply_config_defaults(args, config)
        if getattr(args, "preset", ""):
            _apply_preset(args, config)
        if not args.output:
            args.output = None
        from interfaces.cli import launch_cli
        launch_cli(args)


if __name__ == "__main__":
    main()