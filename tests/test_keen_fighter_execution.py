"""Keen Fighter only protects its holder when the opponent doubles.

It compares both sides' stats, so it must run in the post-stats loop.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))

PREBATTLE = ROOT / "EngineHacks/SkillSystem/Skills/PreBattleSkills"
SRC = PREBATTLE / "KeenFighter/KeenFighter.s"
HOLDER = 0x02001000
FOE = 0x02001100
BATTLE_STATS = 0x0203A3D8


class KeenFighterTests(unittest.TestCase):
    def setUp(self):
        try:
            from thumb_harness import AS, Harness, assemble, symbol_offsets
        except ImportError:
            raise unittest.SkipTest("unicorn not installed")
        if not AS.is_file():
            raise unittest.SkipTest("devkitARM not present")
        self.Harness = Harness
        self.code = assemble(SRC)
        self.stop = symbol_offsets(SRC)["GoBack"] + 4  # bx r0

    def _defense(self, holder_speed, foe_speed, present=True, foe_atk=14):
        """Holder has 2 defense, foe has 14 attack: 12 damage, a quarter is 3."""
        code = self.code + struct.pack("<II", 0, 1)
        h = self.Harness(code, skill_present=present)
        for base, atk, defense, speed in ((HOLDER, 9, 2, holder_speed),
                                          (FOE, foe_atk, 0, foe_speed)):
            unit = bytearray(0x80)
            struct.pack_into("<I", unit, 4, 0x08BE0000)
            struct.pack_into("<hhh", unit, 0x5A, atk, defense, speed)
            h.seed(base, bytes(unit))
        h.seed(BATTLE_STATS, struct.pack("<H", 1))
        h.run(self.stop, regs={"r0": HOLDER, "r1": FOE})
        return struct.unpack("<h", h.read(HOLDER + 0x5C, 2))[0]

    def test_opponent_doubling_cuts_damage_by_a_quarter(self):
        self.assertEqual(self._defense(5, 9), 5)

    def test_quarter_rounds_down(self):
        self.assertEqual(self._defense(5, 9, foe_atk=9), 3)  # 7 damage, -1

    def test_one_point_short_of_doubling(self):
        self.assertEqual(self._defense(5, 8), 2)

    def test_holder_doubling_gives_nothing(self):
        self.assertEqual(self._defense(9, 5), 2)

    def test_without_the_skill(self):
        self.assertEqual(self._defense(5, 9, present=False), 2)

    def test_runs_after_both_sides_have_stats(self):
        text = (PREBATTLE / "PreBattleSkills.event").read_text(encoding="utf-8")
        post = text.split("\nPostStatsList:", 1)[1].split("POIN 0", 1)[0]
        for name in ("KeenFighter", "SteadyBrawler"):
            self.assertIn(name, post.split())


if __name__ == "__main__":
    unittest.main()
