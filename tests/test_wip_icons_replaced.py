"""Skills that showed the WIP placeholder and have an icon in C-SkillSystem now use it."""
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "EngineHacks" / "SkillSystem"
NAMES = ("BidingBlow", "LastWord", "DrawBack", "Sacrifice", "ArdentSacrifice", "ReciprocalAid")


class WipIconTests(unittest.TestCase):
    def test_each_skill_has_its_own_drawn_icon(self):
        text = (SKILLS / "skill_icons.event").read_text(encoding="utf-8")
        wip = (SKILLS / "SkillIcons" / "WIP.dmp").read_bytes()
        for name in NAMES:
            with self.subTest(name):
                self.assertRegex(
                    text,
                    rf'ORG SkillIcon\({name}ID\)\s+#incbin "SkillIcons/{name}\.dmp"',
                )
                icon = (SKILLS / "SkillIcons" / f"{name}.dmp").read_bytes()
                self.assertEqual(len(icon), 128)
                self.assertNotEqual(icon, wip)
                self.assertGreater(len(set(icon)), 2, "icon is blank")


if __name__ == "__main__":
    unittest.main()
