"""Current skill IDs from skill_definitions.event.

Which skills are switched on is editor data, so tests must not hardcode it.
A disabled skill resolves to SKILL_OFF (255), which is also what the installer
writes into that skill's ID link.
"""
import re
from pathlib import Path

DEFS = Path(__file__).resolve().parents[1] / "EngineHacks/SkillSystem/skill_definitions.event"
SKILL_OFF = 255


def skill_id(name):
    """Resolve e.g. "GutsID" to its number, following aliases."""
    text = DEFS.read_text(encoding="utf-8", errors="replace")
    value = name
    while not value.isdigit():
        if value == "SKILL_OFF":
            return SKILL_OFF
        match = re.search(rf"(?m)^\s*#define\s+{value}\s+(\w+)", text)
        if match is None:
            raise AssertionError(f"{value} is not defined")
        value = match.group(1)
    return int(value)
