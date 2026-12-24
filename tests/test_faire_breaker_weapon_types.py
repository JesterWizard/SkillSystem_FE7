"""Faire and Breaker skills must pick the skill that matches the weapon type.

FE7 item weapon types: sword, lance, axe, bow, staff, anima, light, dark.
"""
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))

PREBATTLE = ROOT / "EngineHacks/SkillSystem/Skills/PreBattleSkills"
FAIRE_SRC = PREBATTLE / "FaireSkills/FaireCheck.s"
WEAPON_TYPES = ("Sword", "Lance", "Axe", "Bow", "Staff", "Anima", "Light", "Dark")

GET_ITEM_INDEX = 0x080171B4
GET_ITEM_DATA = 0x080174AC
SKILLTESTER = 0x08F00000
ID_LIST = 0x02000100
ITEM_DATA = 0x02000200
UNIT = 0x02001000


class WeaponTypeListTests(unittest.TestCase):
    def _check(self, event, suffix):
        text = event.read_text(encoding="utf-8", errors="replace")
        match = re.search(rf"IDList:\s*\r?\nBYTE ([A-Za-z]+{suffix}ID[^\r\n]*)", text)
        self.assertIsNotNone(match)
        names = match.group(1).split()[: len(WEAPON_TYPES)]
        self.assertEqual(names, [f"{t}{suffix}ID" for t in WEAPON_TYPES])

    def test_faire_list_follows_weapon_type_order(self):
        self._check(PREBATTLE / "FaireSkills/FaireSkills.event", "faire")

    def test_breaker_list_follows_weapon_type_order(self):
        self._check(PREBATTLE / "BreakerSkills/BreakerSkills.event", "breaker")


class FaireExecutionTests(unittest.TestCase):
    def setUp(self):
        try:
            from thumb_harness import AS, Harness, assemble, symbol_offsets
        except ImportError:
            raise unittest.SkipTest("unicorn not installed")
        if not AS.is_file():
            raise unittest.SkipTest("devkitARM not present")
        self.Harness = Harness
        self.code = assemble(FAIRE_SRC)
        self.stop = symbol_offsets(FAIRE_SRC)["NoSkill"] + 4  # bx r0

    def _attack_after(self, weapon_type, owned_skill):
        """Skill IDs in the seeded list are 100 + weapon type."""
        code = self.code + struct.pack("<II", SKILLTESTER, ID_LIST)

        def call(target, r0, r1):
            target &= ~1
            if target == GET_ITEM_INDEX:
                return r0 & 0xFF
            if target == GET_ITEM_DATA:
                return ITEM_DATA
            if target == SKILLTESTER:
                return int(r1 == owned_skill)
            raise AssertionError(f"unexpected call to {target:#x}")

        h = self.Harness(code, intercept_calls=call)
        h.seed(ID_LIST, bytes(range(100, 108)))
        h.seed(ITEM_DATA, bytes(7) + bytes([weapon_type]) + bytes(28))
        unit = bytearray(0x80)
        struct.pack_into("<H", unit, 0x4A, 0x2E01)
        struct.pack_into("<H", unit, 0x5A, 10)
        h.seed(UNIT, bytes(unit))
        h.run(self.stop, regs={"r0": UNIT})
        return struct.unpack("<H", h.read(UNIT + 0x5A, 2))[0]

    def test_matching_faire_adds_four_attack(self):
        for weapon_type in range(8):
            with self.subTest(weapon_type=weapon_type):
                self.assertEqual(self._attack_after(weapon_type, 100 + weapon_type), 14)

    def test_other_faire_adds_nothing(self):
        self.assertEqual(self._attack_after(0, 104), 10)


if __name__ == "__main__":
    unittest.main()
