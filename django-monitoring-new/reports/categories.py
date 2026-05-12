
"""Category resolver.

Maps a package_name to one of: Games / Social / Communication /
Education / Entertainment / Other.

Resolution order:
  1. AppCategory DB row (curated or manual override)
  2. Android ApplicationInfo.category shipped by the child app
  3. Keyword heuristics on the package name
  4. Fallback 'Other'
"""

from __future__ import annotations

from typing import Iterable

from .models import AppCategory

CATEGORIES = ('Games', 'Social', 'Communication', 'Education', 'Entertainment', 'Other')

# Android ApplicationInfo.category constants → our semantic category.
# Ref: android.content.pm.ApplicationInfo.CATEGORY_*  (int values, API 26+).
_ANDROID_CATEGORY_MAP = {
    0: 'Games',          # CATEGORY_GAME
    1: 'Entertainment',  # CATEGORY_AUDIO
    2: 'Entertainment',  # CATEGORY_VIDEO
    3: 'Other',          # CATEGORY_IMAGE
    4: 'Social',         # CATEGORY_SOCIAL
    5: 'Other',          # CATEGORY_NEWS
    6: 'Other',          # CATEGORY_MAPS
    7: 'Other',          # CATEGORY_PRODUCTIVITY
    8: 'Other',          # CATEGORY_ACCESSIBILITY
}

# Keyword groups ordered by specificity: Communication before Social,
# Entertainment before Social (youtube/netflix/spotify aren't social).
_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ('Communication', (
        'whatsapp', 'telegram', 'discord', 'messenger', 'wechat', 'viber',
        'signal', 'imessage', 'skype', 'zoom', 'googlemeet', 'googlehangouts',
        'slack', 'teams.mobile', 'teams.ipphone', 'microsoft.teams',
        'messaging', 'dialer', 'sms', 'mms', 'rcs',
    )),
    ('Entertainment', (
        'youtube', 'netflix', 'spotify', 'twitch', 'disney', 'primevideo',
        'hulu', 'hbo', 'shazam', 'soundcloud', 'audible', 'deezer', 'tidal',
        'applemusic', 'amazonmusic', 'videos', 'mediaplayer', 'crunchyroll',
        'peacock', 'paramount', 'apple.tv',
    )),
    ('Education', (
        'duolingo', 'khanacademy', 'coursera', 'edx', 'brilliant', 'photomath',
        'quizlet', 'wikipedia', 'babbel', 'memrise', 'mathway', 'classroom',
        'edu', 'learn', 'study', 'school', 'geogebra', 'anki',
    )),
    ('Social', (
        'instagram', 'facebook', 'snapchat', 'twitter', 'tiktok', 'reddit',
        'pinterest', 'linkedin', 'bereal', 'tumblr', 'mastodon', 'threads',
    )),
    ('Games', (
        'roblox', 'minecraft', 'fortnite', 'gameloft', 'supercell', 'rovio',
        'king.com', 'voodoo', 'unity3d', 'com.game', 'amongus', 'clashofclans',
        'clashroyale', 'pubg', 'genshin', 'callofduty', 'candycrush', 'subwaysurfers',
        '.game.', '.games.', 'chess', 'puzzle', 'arcade', 'casino',
    )),
)


def _keyword_match(pkg_lower: str) -> str | None:
    for category, keywords in _KEYWORDS:
        for kw in keywords:
            if kw in pkg_lower:
                return category
    return None


def resolve_category(package_name: str, android_category: int | None = None) -> str:
    """Resolve a single package. Returns one of CATEGORIES."""
    if not package_name:
        return 'Other'
    try:
        row = AppCategory.objects.only('category').get(package_name=package_name)
        return row.category
    except AppCategory.DoesNotExist:
        pass

    if android_category is not None and android_category in _ANDROID_CATEGORY_MAP:
        return _ANDROID_CATEGORY_MAP[android_category]

    hit = _keyword_match(package_name.lower())
    if hit:
        return hit

    return 'Other'


def resolve_categories_bulk(
    packages: Iterable[tuple[str, int | None]],
) -> dict[str, str]:
    """Resolve many (package_name, android_category) pairs in one DB hit.

    Returns a dict mapping package_name → category.
    """
    pkgs = [(p, c) for (p, c) in packages if p]
    if not pkgs:
        return {}

    names = [p for (p, _) in pkgs]
    db_hits = {
        row.package_name: row.category
        for row in AppCategory.objects.filter(package_name__in=names).only(
            'package_name', 'category'
        )
    }

    out: dict[str, str] = {}
    for pkg, android_cat in pkgs:
        if pkg in db_hits:
            out[pkg] = db_hits[pkg]
            continue
        if android_cat is not None and android_cat in _ANDROID_CATEGORY_MAP:
            out[pkg] = _ANDROID_CATEGORY_MAP[android_cat]
            continue
        hit = _keyword_match(pkg.lower())
        out[pkg] = hit or 'Other'
    return out
