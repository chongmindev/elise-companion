"""FastAPI app: the input form and the game plan partial."""

import json
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from elise.content.models import Content
from elise.engine.plan import (
    ALLY_ROLES,
    ENEMY_ROLES,
    InvalidLineup,
    ally_section,
    build_plan,
    enemy_section,
)
from elise.engine.resolve import UnknownChampion, resolve_champion
from elise.ingest.ddragon import IngestError
from elise.ingest.icons import IconCache
from elise.ingest.stats import mastery_label, tiers_key
from elise.ui.abilities import make_ability_filter

HERE = Path(__file__).parent
# Display labels in scoreboard order. Elise is always your jungler, so allies have no jungle box.
ROLES = {"top": "Top", "jungle": "Jungle", "mid": "Mid", "bot": "Bot", "support": "Support"}
ALLY_FIELDS = [f"ally_{r}" for r in ALLY_ROLES]
ENEMY_FIELDS = [f"enemy_{r}" for r in ENEMY_ROLES]
ICON_CACHE_HEADERS = {"Cache-Control": "public, max-age=604800"}
SMALL_SAMPLE = 20  # fewer games than this: the win rate is shown greyed out


def _pct(wins: int, games: int) -> str:
    return f"{int(100 * wins / games + 0.5)}%" if games else "–"  # halves round up


def _script_json(data) -> str:
    """JSON that is safe inside a <script> element (no "</script>" can appear)."""
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")


def create_app(
    content: Content,
    names: dict[str, str],
    korean_names: dict[str, str] | None = None,
    icons: IconCache | None = None,
    stats: dict | None = None,
    abilities: dict[str, list[dict]] | None = None,
    descriptions: dict[str, dict[int, str]] | None = None,
) -> FastAPI:
    """`names` are English display names (shown in the page); `korean_names` are also
    accepted as input. Without `icons`, icon URLs 404 and the page shows plain letters.
    `stats` is the high-elo summary from data/stats/elise.json (None: not built yet).
    `abilities` (from champion_abilities) turns other champions' ability names into icons.
    `descriptions` ({"item"|"rune": {id: text}}) are in-game texts shown when hovering icons."""
    korean_names = korean_names or {}
    app = FastAPI(title="Elise Companion")
    app.state.content = content
    app.state.names = names
    app.state.korean_names = korean_names
    app.state.icons = icons
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")
    abilities = abilities or {}
    templates.env.filters["ability_icons"] = make_ability_filter(abilities, names)
    ability_images = {(a["kind"], a["image"]) for rows in abilities.values() for a in rows}
    templates.env.globals["pct"] = _pct
    templates.env.globals["SMALL_SAMPLE"] = SMALL_SAMPLE
    descriptions = descriptions or {}
    templates.env.globals["describe"] = lambda kind, key: descriptions.get(kind, {}).get(key)
    jungler_record = {r["champion"]: r for r in (stats or {}).get("vs_jungler", [])}
    ally_record = {r["champion"]: r for r in (stats or {}).get("with_ally", [])}
    # Dropdown entries, sorted by English name. Elise is you, so she's left out.
    champion_data = _script_json(sorted(
        ({"id": cid, "en": en, "ko": korean_names.get(cid, "")}
         for cid, en in names.items() if cid != "Elise"),
        key=lambda c: c["en"],
    ))

    def _icon(fetch, key) -> FileResponse:
        if icons is None:
            raise HTTPException(404)
        try:
            path = fetch(key)
        except (KeyError, IngestError):
            raise HTTPException(404) from None
        return FileResponse(path, media_type="image/png", headers=ICON_CACHE_HEADERS)

    @app.get("/icons/ability/{name}.png")
    def ability_icon(name: str):
        return _icon(lambda n: icons.ability(n), name)

    @app.get("/icons/champion/{champion_id}.png")
    def champion_icon(champion_id: str):
        if champion_id not in names:
            raise HTTPException(404)
        return _icon(lambda c: icons.champion(c), champion_id)

    @app.get("/icons/champ-ability/{kind}/{image}.png")
    def champion_ability_icon(kind: str, image: str):
        if (kind, image) not in ability_images:
            raise HTTPException(404)
        return _icon(lambda k: icons.champion_ability(*k), (kind, image))

    @app.get("/icons/item/{item_id}.png")
    def item_icon(item_id: int):
        return _icon(lambda i: icons.item(i), item_id)

    @app.get("/icons/spell/{key}.png")
    def spell_icon(key: int):
        return _icon(lambda k: icons.spell(k), key)

    @app.get("/icons/rune/{rune_id}.png")
    def rune_icon(rune_id: int):
        return _icon(lambda r: icons.rune(r), rune_id)

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        return templates.TemplateResponse(
            request,
            "index.html",
            {"roles": ROLES, "champion_data": champion_data},
        )

    @app.get("/stats", response_class=HTMLResponse)
    def stats_page(request: Request, tier: Annotated[list[str] | None, Query()] = None,
                   mastery: str | None = None):
        stats_ = stats or {}
        tier = tier or []
        by_mastery = stats_.get("by_mastery", {})
        base = stats
        if mastery:  # "" is "Any"
            if mastery not in by_mastery:
                raise HTTPException(404, f"No stats for Elise mastery {mastery!r}")
            base = {**stats, **by_mastery[mastery]}
        by_tier = stats_.get("by_tier", {})
        tier_names = [r["tier"] for r in stats_.get("tiers", []) if r["tier"] in by_tier]
        unknown = [t for t in tier if t not in tier_names]
        if unknown:
            raise HTTPException(404, f"No stats for tier {unknown[0]!r}")
        picked = tiers_key(tier).split("|") if tier else []
        view = base
        if picked and len(picked) < len(tier_names):
            key = tiers_key(picked)
            if key not in base.get("by_tier", {}):
                raise HTTPException(404, f"No stats for {key!r} at that mastery")
            view = {**base, **base["by_tier"][key]}
        else:
            picked = []  # none or every tier ticked: all games
        steps = [(str(m), mastery_label(m), m) for m in sorted(map(int, by_mastery))]
        return templates.TemplateResponse(
            request, "stats.html", {"stats": view, "names": names, "picked": picked,
                                    "tier_names": tier_names, "mastery_steps": steps,
                                    "mastery": mastery or ""}
        )

    @app.get("/vs/{champion_id}", response_class=HTMLResponse)
    def vs_jungler(request: Request, champion_id: str):
        """How to play against one enemy jungler: the same section as in a game plan."""
        if champion_id not in names or champion_id == "Elise":
            raise HTTPException(404)
        return templates.TemplateResponse(
            request,
            "vs.html",
            {"e": enemy_section(champion_id, "jungle", content), "names": names,
             "has_stats": stats is not None, "jungler_record": jungler_record},
        )

    @app.get("/with/{champion_id}", response_class=HTMLResponse)
    def with_ally(request: Request, champion_id: str):
        """How to play with one ally, in the position they usually play with Elise."""
        if champion_id not in names or champion_id == "Elise":
            raise HTTPException(404)
        role = ally_record.get(champion_id, {}).get("role")
        return templates.TemplateResponse(
            request,
            "with.html",
            {"a": ally_section(champion_id, role, content), "names": names,
             "has_stats": stats is not None, "ally_record": ally_record},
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
            label = field.replace("_", " ")
            try:
                resolved[field] = resolve_champion(raw, names, korean_names)
            except UnknownChampion:
                if not raw.strip():
                    return error(f"Fill in every box ({label} is empty).")
                return error(f'Unknown champion: "{raw}" ({label})')
        try:
            game_plan = build_plan(
                {r: resolved[f"ally_{r}"] for r in ALLY_ROLES},
                {r: resolved[f"enemy_{r}"] for r in ENEMY_ROLES},
                content,
            )
        except InvalidLineup as e:
            return error(str(e))
        return templates.TemplateResponse(
            request,
            "plan.html",
            {"plan": game_plan, "names": names, "roles": ROLES, "has_stats": stats is not None,
             "jungler_record": jungler_record, "ally_record": ally_record},
        )

    return app

