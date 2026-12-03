"""Write LibreChat's configuration from agent/, so both runtimes run the same agent.

start.sh runs it before starting LibreChat (rerun it, then restart LibreChat, after editing agent/):

    docker compose run --rm --no-deps jupyter python -m agent.librechat_config
    docker compose restart librechat

It writes librechat/librechat.yaml (generated, gitignored). There is no LibreChat agent object
to provision: a single model spec, "Glass Box FDA", carries the system prompt, the model and
reasoning effort, the three tools (agent/mcp_server.py, which LibreChat starts itself) and the
skills (agent/skills/, mounted as LibreChat's deployment skills). LibreChat builds the agent
from the spec on every chat.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml

from agent import settings
from agent.mcp_server import SERVER_NAME
from agent.strands_agent import SYSTEM_PROMPT_PATH

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "librechat" / "librechat.yaml"
CONFIG_VERSION = (
    "1.3.19"  # the librechat.yaml schema version LibreChat v0.8.9 ships with
)
SPEC_NAME = "glassbox-fda"
SPEC_LABEL = "Glass Box FDA"
MCP_SERVER_SCRIPT = (
    "/opt/glassbox/agent/mcp_server.py"  # ./agent is mounted at /opt/glassbox/agent
)
# The agent's icon: the agency logo (branding/icon.svg), copied in by branding/apply.sh
SPEC_ICON_URL = "/assets/glassbox-icon.svg"
# The FDA palette. LibreChat v0.8.9 writes interface.theme as inline values on <html>, every one
# of its color tokens resolved (ours, values derived from ours, and its stock palette for the
# rest), so the whole app is navy with white text. The chat area is white with dark text:
# branding/theme.css sets CHAT_COLORS on the <main> that holds the message box, overriding every
# token that would otherwise differ there. tests/test_librechat.py checks theme.css matches.
# Values are "R G B" strings (LibreChat rejects hex). See developer.md.
#
#   Dominant  (60%)  #007cba  0 124 186   primary buttons, links, focus rings in the chat area
#   Secondary (30%)  #222c67  34 44 103   sidebar, menus, dialogs, login page
#   Accent     (8%)  #a0a0a3  160 160 163 borders
#   Chat area        #ffffff  white, with dark text, so answers, tables and code are easy to read
#   Code boxes       #9196b3  145 150 179 the secondary navy lightened 50% toward white
_BLUE, _BLUE_DARK = "0 124 186", "0 104 156"
_NAVY, _NAVY_LIGHT, _NAVY_LIGHTER = "34 44 103", "46 58 128", "58 71 147"
_GRAY = "160 160 163"
_WHITE, _OFF_WHITE, _LIGHT_TEXT = "255 255 255", "236 236 240", "224 224 228"

APP_COLORS = {
    # Dominant: buttons
    "rgb-presentation": _BLUE,
    "rgb-header-primary": _BLUE,
    "rgb-header-hover": _BLUE_DARK,
    "rgb-header-button-hover": _BLUE_DARK,
    "rgb-surface-submit": _BLUE,
    "rgb-surface-submit-hover": _BLUE_DARK,
    "rgb-button-primary": _BLUE,
    "rgb-button-primary-hover": _BLUE_DARK,
    # Secondary: the sidebar, menus, dialogs and the login page
    "rgb-surface-primary": _NAVY,
    "rgb-surface-primary-alt": _NAVY,
    "rgb-surface-primary-contrast": _NAVY_LIGHT,
    "rgb-surface-secondary": _NAVY,
    "rgb-surface-secondary-alt": _NAVY_LIGHT,
    "rgb-surface-tertiary": _NAVY_LIGHT,
    "rgb-surface-tertiary-alt": _NAVY_LIGHT,
    "rgb-surface-chat": _NAVY,
    "rgb-surface-dialog": _NAVY,
    "rgb-surface-sidebar": _NAVY,
    "rgb-surface-menu": _NAVY,
    "rgb-surface-popover": _NAVY,
    "rgb-select-fill": _NAVY,
    "rgb-field-fill": _NAVY,
    "rgb-field-text": _WHITE,
    "rgb-surface-code": "26 34 80",
    # Hover and selected states: lighter shades of the secondary color
    "rgb-surface-hover": _NAVY_LIGHT,
    "rgb-surface-hover-alt": _NAVY_LIGHTER,
    "rgb-surface-active": _NAVY_LIGHTER,
    "rgb-surface-active-alt": _NAVY_LIGHT,
    "rgb-surface-composer-hover": _NAVY_LIGHT,
    # Text: light on both brand colors
    "rgb-text-primary": _WHITE,
    "rgb-text-secondary": _OFF_WHITE,
    "rgb-text-secondary-alt": _LIGHT_TEXT,
    "rgb-text-tertiary": _LIGHT_TEXT,
    "rgb-text-muted": _LIGHT_TEXT,
    # Accent: borders, focus rings and highlights
    "rgb-border-light": _GRAY,
    "rgb-border-medium": _GRAY,
    "rgb-border-medium-alt": _GRAY,
    "rgb-border-heavy": _GRAY,
    "rgb-border-xheavy": _GRAY,
    "rgb-ring-primary": _GRAY,
    "rgb-accent-primary": _WHITE,
    "rgb-accent-primary-hover": _OFF_WHITE,
}

_PALE, _TINT, _TINT_DARK = "242 247 251", "229 241 248", "214 233 244"
_DARK_TEXT, _DARK_TEXT_2, _DARK_TEXT_3 = "33 37 41", "73 80 87", "90 97 104"
_CODE = "145 150 179"

CHAT_COLORS = {
    # The page, the bar above it and the message box
    "rgb-presentation": _WHITE,
    "rgb-header-primary": _WHITE,
    "rgb-header-hover": "240 246 250",
    "rgb-header-button-hover": "240 246 250",
    "rgb-surface-chat": _WHITE,
    "rgb-surface-composer-hover": _PALE,
    "rgb-surface-composer": _WHITE,
    "rgb-surface-canvas": _WHITE,
    "rgb-page-canvas": _WHITE,
    # Text: dark on white
    "rgb-text-primary": _DARK_TEXT,
    "rgb-text-secondary": _DARK_TEXT_2,
    "rgb-text-secondary-alt": _DARK_TEXT_3,
    "rgb-text-tertiary": _DARK_TEXT_3,
    "rgb-text-muted": _DARK_TEXT_3,
    "rgb-field-text": _DARK_TEXT,
    "rgb-table-header-text": _DARK_TEXT,
    "rgb-badge-label": _DARK_TEXT,
    "rgb-shimmer-base": _DARK_TEXT,
    "rgb-dialog-title": _DARK_TEXT,
    "rgb-text-tooltip": _DARK_TEXT,
    "rgb-avatar-text": _DARK_TEXT,
    # Accent, links and focus: the dominant blue
    "rgb-accent-primary": _BLUE,
    "rgb-accent-primary-hover": _BLUE_DARK,
    "rgb-link": _BLUE_DARK,
    "rgb-link-prose": _BLUE_DARK,
    "rgb-ring-primary": _BLUE,
    "rgb-focus-outline": _BLUE,
    "rgb-focus-control": _DARK_TEXT,
    "rgb-border-field-focus": _DARK_TEXT,
    # Code boxes: the secondary navy lightened 50% toward white, with dark code text. Every
    # syntax color has at least 4.5:1 contrast on it (WCAG AA).
    "rgb-surface-code": _CODE,
    "rgb-surface-code-body": _CODE,
    "rgb-surface-code-inline": _TINT,
    "rgb-syntax-text": "20 22 40",
    "rgb-syntax-comment": "44 47 68",
    "rgb-syntax-meta": "44 47 68",
    "rgb-syntax-builtin": "73 41 0",
    "rgb-syntax-keyword": "10 30 120",
    "rgb-syntax-string": "0 56 38",
    "rgb-syntax-attr": "92 16 58",
    "rgb-syntax-title": "98 15 11",
    # Surfaces: white, and pale tints of the dominant blue
    "rgb-surface-primary": _WHITE,
    "rgb-surface-primary-alt": _PALE,
    "rgb-surface-secondary": _PALE,
    "rgb-surface-secondary-alt": _TINT,
    "rgb-surface-tertiary": _TINT,
    "rgb-surface-tertiary-alt": _PALE,
    "rgb-surface-hover": _TINT,
    "rgb-surface-hover-alt": _TINT_DARK,
    "rgb-surface-active": _TINT_DARK,
    "rgb-surface-active-alt": _TINT,
    "rgb-surface-dialog": _WHITE,
    "rgb-surface-user-message": _TINT,
    "rgb-surface-menu": _WHITE,
    "rgb-surface-popover": _WHITE,
    "rgb-select-fill": _WHITE,
    "rgb-field-fill": _WHITE,
    "rgb-table-header-fill": _TINT,
    "rgb-avatar-placeholder": _PALE,
    "rgb-drawer-edge": _PALE,
    "rgb-surface-pressed": _TINT,
    "rgb-chart-widget-surface": _WHITE,
    "rgb-surface-tooltip": _WHITE,
    "rgb-surface-card": _PALE,
    "rgb-surface-card-hover": _TINT,
    "rgb-surface-nav-hover": _TINT,
    "rgb-surface-nav-selected": _TINT,
    "rgb-surface-tab-selected": _TINT,
    "rgb-surface-search": _PALE,
    "rgb-switch-thumb": _WHITE,
    "rgb-checkbox-fill": _WHITE,
}

GEMINI_ENDPOINT = "Gemini"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"

# Shown on a new chat. Each is the exact text of a benchmark question in tests/questions.yaml
# (q008, q029, q030, q017), so every demo prompt is regression-tested: three table-shaped
# questions, then one the data cannot answer.
CONVERSATION_STARTERS = [
    "For fiscal year 2024, how many recall events were there in each recall class?",
    "Please break down the number of recalls by product type for fiscal year 2025.",
    (
        "Which five states had the most inspections in fiscal year 2025, "
        "and how many inspections did each have?"
    ),
    "How many warning letters did the FDA issue to drug manufacturers in fiscal year 2025?",
]


def theme() -> dict:
    """interface.theme: the app palette, the same in light and dark mode, as today's look.

    LibreChat's high-contrast modes always take priority over a deployment theme.
    """
    modes = {mode: {"colors": dict(APP_COLORS)} for mode in ("light", "dark")}
    return {"version": 1, "name": "FDA", "modes": modes}


def chat_area_css() -> str:
    """CHAT_COLORS as CSS declarations, for the scoped block in branding/theme.css.

    After editing CHAT_COLORS, paste the output into that block:
        docker compose run --rm --no-deps jupyter python -c \\
            "from agent.librechat_config import chat_area_css; print(chat_area_css())"
    """
    return "\n".join(
        f"  --{token.removeprefix('rgb-')}: {value};"
        for token, value in CHAT_COLORS.items()
    )


def endpoint_for(model_id: str) -> str:
    """LibreChat endpoint that serves the model: OpenAI, or Gemini's OpenAI-compatible API."""
    return GEMINI_ENDPOINT if model_id.startswith("gemini") else "openAI"


def model_spec(model_id: str) -> dict:
    """The agent as a LibreChat model spec. Only the system prompt and reasoning effort are set."""
    effort = settings.reasoning_effort()
    return {
        "name": SPEC_NAME,
        "label": SPEC_LABEL,
        "description": "FDA inspections, citations and recalls, with the work shown.",
        "iconURL": SPEC_ICON_URL,
        "default": True,
        "showOnLanding": True,
        "conversation_starters": CONVERSATION_STARTERS,
        # The three tools and the skills, plus LibreChat's ask_user_question, which shows a
        # clarifying question as a small form with clickable options and pauses until the
        # user answers. LibreChat's other tools (web search, code execution, file search,
        # memory) are off because the spec doesn't turn them on.
        "mcpServers": [SERVER_NAME],
        "skills": True,
        "askUserQuestion": True,
        "preset": {
            "endpoint": endpoint_for(model_id),
            "model": model_id,
            "promptPrefix": SYSTEM_PROMPT_PATH.read_text(),
            **({"reasoning_effort": effort} if effort else {}),
        },
    }


def build_config(model_id: str, gemini_key: bool = False) -> dict:
    """The whole librechat.yaml. Gemini is offered when its key is set or the agent uses it."""
    endpoints = [endpoint_for(model_id)]
    if (
        gemini_key or model_id.startswith("gemini")
    ) and GEMINI_ENDPOINT not in endpoints:
        endpoints.append(GEMINI_ENDPOINT)
    config: dict = {
        "version": CONFIG_VERSION,
        "cache": True,
        "interface": {
            # The plain models stay selectable next to Glass Box FDA, so a demo can show what
            # the model does on its own. Hiding them is a customization for later.
            "modelSelect": True,
            "customWelcome": "Ask a question about FDA inspections, citations and recalls.",
            "skills": {"use": True, "create": False, "share": False, "public": False},
            # Set explicitly, so a change of LibreChat default can't alter the demo silently:
            # the disclaimer and policy links at the bottom of the page, and the avatar and
            # name above every answer (both v0.8.9 defaults).
            "landingFooter": True,
            "messageAuthor": "always",
            "theme": theme(),
        },
        "endpoints": {
            "agents": {
                # No deferred tool search, code, web, files, memory or helper agents: the model
                # sees our three tools, LibreChat's skill loader and ask_user_question.
                "capabilities": ["tools", "skills", "ask_user_question"],
            },
        },
        "modelSpecs": {
            "enforce": False,
            "prioritize": True,
            "addedEndpoints": endpoints,
            "list": [model_spec(model_id)],
        },
        "mcpServers": {
            SERVER_NAME: {
                "type": "stdio",
                "command": "uv",
                "args": ["run", "--quiet", "--script", MCP_SERVER_SCRIPT],
                # Same read-only role as Strands. LibreChat substitutes the value from its own
                # environment when it starts the server.
                "env": {"FDA_DATABASE_URL": "${FDA_DATABASE_URL}"},
                # Reached through the Glass Box FDA spec, not offered as a chat toggle.
                "chatMenu": False,
                "timeout": 120000,
            },
        },
    }
    if GEMINI_ENDPOINT in endpoints:
        config["endpoints"]["custom"] = [
            {
                "name": GEMINI_ENDPOINT,
                "apiKey": "${GEMINI_API_KEY}",
                "baseURL": GEMINI_BASE_URL,
                "models": {
                    "default": [model_id] if endpoints[0] == GEMINI_ENDPOINT else [],
                    "fetch": True,
                },
                "titleConvo": True,
            }
        ]
    return config


class _Dumper(yaml.SafeDumper):
    """Writes multi-line strings (the system prompt) as readable YAML blocks."""


_Dumper.add_representer(
    str,
    lambda dumper, value: dumper.represent_scalar(
        "tag:yaml.org,2002:str", value, style="|" if "\n" in value else None
    ),
)


def render(config: dict) -> str:
    header = (
        "# Generated by agent/librechat_config.py from agent/ and .env; do not edit here.\n"
        "# Rerun: docker compose run --rm --no-deps jupyter python -m agent.librechat_config\n"
    )
    return header + yaml.dump(
        config, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=100
    )


def main() -> None:
    model_id = os.environ["LLM_MODEL_ID"]
    config = build_config(model_id, gemini_key=bool(os.environ.get("GEMINI_API_KEY")))
    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    OUTPUT_PATH.write_text(render(config))
    print(
        f"Wrote {OUTPUT_PATH.relative_to(OUTPUT_PATH.parent.parent)} ({SPEC_LABEL} on {model_id})"
    )


if __name__ == "__main__":
    main()
