"""FastAPI app: the input form and the game plan partial."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from elise.content.models import Content
from elise.engine.plan import InvalidLineup, build_plan
from elise.engine.resolve import UnknownChampion, resolve_champion

HERE = Path(__file__).parent
ALLY_FIELDS = [f"ally{i}" for i in range(1, 5)]
ENEMY_FIELDS = [f"enemy{i}" for i in range(1, 6)]


def create_app(
    content: Content, names: dict[str, str], korean_names: dict[str, str] | None = None
) -> FastAPI:
    """`names` are English display names (shown in the page); `korean_names` are also
    accepted as input."""
    korean_names = korean_names or {}
    app = FastAPI(title="Elise Companion")
    app.state.content = content
    app.state.names = names
    app.state.korean_names = korean_names
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")
    # Dropdown suggestions: English names, then Korean. Elise is you, so she's left out.
    suggestions = [
        name
        for source in (names, korean_names)
        for name in sorted(n for cid, n in source.items() if cid != "Elise")
    ]

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        return templates.TemplateResponse(
            request,
            "index.html",
            {"allies": ALLY_FIELDS, "enemies": ENEMY_FIELDS, "suggestions": suggestions},
        )

    @app.post("/plan", response_class=HTMLResponse)
    async def plan(request: Request):
        form = await request.form()

        def error(message: str):
            return templates.TemplateResponse(
                request, "error.html", {"message": message}, status_code=422
            )

        resolved: dict[str, str] = {}
        for field in ALLY_FIELDS + ENEMY_FIELDS:
            raw = str(form.get(field, ""))
            label = f"{field[:-1]} {field[-1]}"
            try:
                resolved[field] = resolve_champion(raw, names, korean_names)
            except UnknownChampion:
                if not raw.strip():
                    return error(f"Fill in every box ({label} is empty).")
                return error(f'Unknown champion: "{raw}" ({label})')
        try:
            game_plan = build_plan(
                [resolved[f] for f in ALLY_FIELDS], [resolved[f] for f in ENEMY_FIELDS], content
            )
        except InvalidLineup as e:
            return error(str(e))
        return templates.TemplateResponse(
            request, "plan.html", {"plan": game_plan, "names": names}
        )

    return app

