import re
from html import unescape

from backend.matching.profile import Skill

ALIASES = {"k8s": "kubernetes", "js": "javascript", "postgres": "postgresql"}
PROFICIENCY = {"beginner": 1, "intermediate": 2, "advanced": 3}


def plain(text: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", unescape(text)).casefold().split())


def mentions(text: str, name: str) -> bool:
    return bool(
        re.search(r"(?<![\w+#])" + re.escape(name.casefold()) + r"(?![\w+#])", text)
    )


def skill_score(
    skills: list[Skill], text: str
) -> tuple[float | None, list[str], list[str]]:
    matched, missing = [], []
    earned = possible = 0
    for skill in skills:
        name = skill.name.casefold()
        canonical = ALIASES.get(name, name)
        terms = [
            canonical,
            *(alias for alias, target in ALIASES.items() if target == canonical),
        ]
        weight = PROFICIENCY[skill.proficiency] * (2 if skill.must_have else 1)
        possible += weight
        if any(mentions(text, term) for term in terms):
            earned += weight
            matched.append(skill.name)
        else:
            missing.append(skill.name)
    return (100 * earned / possible if possible else None), matched, missing
