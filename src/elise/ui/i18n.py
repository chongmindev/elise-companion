"""Page language. Korean is the default; the top-bar button switches to English.

Templates wrap English text in t("..."); KO maps it to Korean. Text missing from KO
shows in English. Riot's own text (champion, item and rune names and descriptions)
comes from Data Dragon's ko_KR files instead, and hand-written tips from their *_ko
fields.
"""

from contextvars import ContextVar

LANGS = ("ko", "en")
DEFAULT_LANG = "ko"
COOKIE = "lang"

current: ContextVar[str] = ContextVar("lang", default="en")


def lang() -> str:
    return current.get()


def t(text: str, **values) -> str:
    """`text` in the page language, with {placeholders} filled from `values`."""
    if current.get() == "ko":
        text = KO.get(text, text)
    return text.format(**values) if values else text


def localized(obj, field: str) -> str | None:
    """obj.<field>_ko in Korean mode when it's written, else obj.<field>."""
    if current.get() == "ko":
        ko = getattr(obj, f"{field}_ko", None)
        if ko:
            return ko
    return getattr(obj, field)


class LanguageMiddleware:
    """Sets the page language for each request from the "lang" cookie."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        chosen = DEFAULT_LANG
        for name, value in scope.get("headers", []):
            if name == b"cookie":
                for part in value.decode("latin-1").split(";"):
                    key, _, val = part.strip().partition("=")
                    if key == COOKIE and val in LANGS:
                        chosen = val
        token = current.set(chosen)
        try:
            await self.app(scope, receive, send)
        finally:
            current.reset(token)


KO: dict[str, str] = {
    # Top bar and game plan form
    "Elise Companion": "엘리스 정글 도우미",
    "Game plan": "게임 플랜",
    "Stats": "통계",
    "Lineup by position": "포지션별 라인업",
    "Your team": "우리 팀",
    "Enemy team": "적 팀",
    "Elise (you)": "엘리스 (나)",
    "Your {role}": "우리 팀 {role}",
    "Enemy {role}": "적 {role}",
    "Top": "탑", "Jungle": "정글", "Mid": "미드", "Bot": "바텀", "Support": "서포터",
    "Fill in every box ({label} is empty).": "모든 칸을 채워 주세요 ({label} 비어 있음).",
    'Unknown champion: "{raw}" ({label})': '알 수 없는 챔피언: "{raw}" ({label})',
    "Enter one ally for top, mid, bot and support, and one enemy for every position.":
        "우리 팀은 탑, 미드, 원딜, 서포터를 한 명씩, 적 팀은 모든 포지션을 한 명씩 입력하세요.",
    "Elise is you. Leave her out; she's always on your team.":
        "엘리스는 나입니다. 빼고 입력하세요. 항상 우리 팀에 있습니다.",
    "Each champion can only appear once: {names}.": "챔피언은 한 번씩만 넣을 수 있습니다: {names}.",
    # Game plan
    "Enemies": "적",
    "Allies": "아군",
    "Watch out": "조심할 것",
    "Go for": "노릴 것",
    "No tips yet": "아직 팁이 없습니다",
    "via {label}": "{label} 기준",
    "unverified, patch {patch}": "미검증, 패치 {patch}",
    "1v1 vs you": "1대1 (나와)",
    "Lv {level}": "{level}레벨",
    "▲ you win": "▲ 내가 유리",
    "● even": "● 비슷",
    "▼ they win": "▼ 상대가 유리",
    "No 1v1 rating yet": "아직 1대1 평가가 없습니다",
    "High-elo Elise vs {name}: won {wins} of {games} games":
        "고티어 엘리스 vs {name}: {games}판 중 {wins}승",
    "High-elo Elise with {name}: won {wins} of {games} games":
        "고티어 엘리스 + {name}: {games}판 중 {wins}승",
    ", small sample": ", 표본 적음",
    "All junglers": "모든 정글",
    "All allies": "모든 아군",
    "No high-elo games vs {name} yet": "아직 {name} 상대 고티어 게임이 없습니다",
    "No high-elo games with {name} yet": "아직 {name}와(과) 함께한 고티어 게임이 없습니다",
    "human form": "인간 형태",
    "spider form": "거미 형태",
    "(hover an icon for its name)": "(아이콘에 마우스를 올리면 이름이 보입니다)",
    "Elise vs {name}": "엘리스 vs {name}",
    "Elise with {name}": "엘리스 + {name}",
    "Combo with them": "함께 쓰는 법",
    # Elise's abilities (official Korean names from Data Dragon ko_KR)
    "Neurotoxin / Venomous Bite": "신경독 / 독이빨",
    "Volatile Spiderling / Skittering Frenzy": "위험한 새끼 거미 / 광란의 질주",
    "Cocoon / Rappel": "고치 / 줄타기",
    "Neurotoxin": "신경독", "Venomous Bite": "독이빨",
    "Volatile Spiderling": "위험한 새끼 거미", "Skittering Frenzy": "광란의 질주",
    "Cocoon": "고치", "Rappel": "줄타기",
    "Spider Form": "거미 형태", "Human Form": "인간 형태",
    "human": "인간", "spider": "거미",
    # Stats page
    "Elise stats": "엘리스 통계",
    "Tiers: {list}": "티어: {list}",
    "All": "전체",
    "Apply": "적용",
    "Any": "전체",
    "Elise mastery: {label}": "엘리스 숙련도: {label}",
    "No stats yet. Download games with scripts/pull_elise_games.py, then run uv run python scripts/build_stats.py and restart the app.":
        "아직 통계가 없습니다. scripts/pull_elise_games.py로 게임을 받은 뒤 uv run python scripts/build_stats.py를 실행하고 앱을 다시 시작하세요.",
    "{n} games": "{n}판",
    "Elise won {wins} ({pct}).": "엘리스 {wins}승 ({pct}).",
    "Patches {first}–{last}.": "패치 {first}–{last}.",
    "Only players with {n}+ Elise mastery.": "엘리스 숙련도 {n}점 이상 플레이어만.",
    "Source: Riot API (KR solo queue), Elise played in the jungle.":
        "출처: Riot API (KR 솔로 랭크), 정글 엘리스 게임.",
    'Hover an icon for its in-game description. These show what top Elise players pick most, not which pick is best: a high win rate on a rare pick is often luck. Rows under {n} games are greyed out. "Pick" is the share of all games.':
        '아이콘에 마우스를 올리면 게임 내 설명이 보입니다. 고수 엘리스들이 가장 많이 고르는 것을 보여 줄 뿐, 무엇이 최선인지는 아닙니다. 드문 선택의 높은 승률은 운인 경우가 많습니다. {n}판 미만인 줄은 흐리게 표시됩니다. "픽률"은 전체 게임 중 비율입니다.',
    "Games": "게임", "Pick": "픽률", "Win": "승률",
    "{n} gold": "{n} 골드",
    "Build": "빌드",
    "Starting items": "시작 아이템", "Items": "아이템",
    "First item": "첫 아이템", "Item": "아이템",
    "First 3 items": "첫 3코어", "Order": "순서",
    "Boots": "신발",
    "Runes and spells": "룬과 스펠",
    "Keystone": "핵심 룬",
    "Summoner spells": "소환사 주문", "Spells": "주문",
    "Full rune pages": "전체 룬 페이지", "Page": "페이지",
    "Skills": "스킬",
    "Skill max order": "스킬 마스터 순서", "Max": "마스터",
    "First three levels": "1–3레벨 스킬", "Levels 1–3": "1–3레벨",
    "How top Elise players build": "고수 엘리스들의 빌드",
    'The highest-mastery players in these games with enough games to show a habit. "#" is their rank by Elise mastery among all players here. Each shows their most common keystone and first 3 items, and in how many of their games they used them. Styles to try, not proof one is better.':
        '이 게임들에서 숙련도가 가장 높고, 습관이 보일 만큼 판수가 많은 플레이어입니다. "#"은 전체 플레이어 중 엘리스 숙련도 순위입니다. 각자 가장 자주 쓴 핵심 룬과 첫 3코어, 그리고 몇 판에서 썼는지 보여 줍니다. 시도해 볼 스타일이지, 더 낫다는 증거는 아닙니다.',
    "Mastery": "숙련도", "Tier": "티어",
    "Objectives": "오브젝트",
    "Elise's win rate when her team took each objective first, and when the enemy did. Taking an objective usually means the team was already ahead, so this shows how much leads matter, not that an objective alone wins games.":
        "엘리스 팀이 각 오브젝트를 먼저 가져갔을 때와 적이 먼저 가져갔을 때의 승률입니다. 오브젝트를 먼저 먹었다는 건 보통 이미 앞서고 있었다는 뜻이라, 오브젝트 하나가 게임을 이기게 한다기보다 리드가 얼마나 중요한지를 보여 줍니다.",
    "Who took it first": "누가 먼저 가져갔나",
    "Objective": "오브젝트", "Elise's team": "엘리스 팀", "Enemy": "적",
    "First blood": "선취점", "First tower": "첫 포탑", "First grub": "첫 공허 유충",
    "First dragon": "첫 드래곤", "Rift Herald": "협곡의 전령", "First Baron": "첫 바론",
    "First inhibitor": "첫 억제기",
    "Grubs Elise's team took": "엘리스 팀이 잡은 공허 유충", "Grubs": "유충",
    "Against each enemy jungler": "상대 정글별",
    "Elise's results in these games by the enemy team's jungler. A whole-game result, not a 1v1. Click a jungler for how to play against them.":
        "적 정글 챔피언별 엘리스의 결과입니다. 1대1이 아니라 게임 전체 결과입니다. 정글을 누르면 상대법이 나옵니다.",
    "Enemy jungler": "상대 정글", "Jungler": "정글",
    "How to play vs {name}": "{name} 상대법",
    "With each ally": "아군별",
    "Elise's results in these games by champion on her own team, in any position. A whole-game result. Click an ally for how to play with them.":
        "우리 팀 챔피언별(포지션 무관) 엘리스의 결과입니다. 게임 전체 결과입니다. 아군을 누르면 같이 하는 법이 나옵니다.",
    "Ally": "아군",
    "How to play with {name}": "{name}와(과) 같이 하는 법",
    "By tier": "티어별",
    "The player's rank when their games were downloaded.": "게임을 받았을 때 플레이어의 티어입니다.",
    "By patch": "패치별", "Patch": "패치",
    "Master+": "마스터+", "Diamond I": "다이아몬드 I", "Diamond II": "다이아몬드 II",
    "Diamond III": "다이아몬드 III", "Diamond IV": "다이아몬드 IV",
}
