"""AI Steal+: what an enemy thief takes from a neighbour.

Calls the vanilla addresses in the built ROM, so the hooks are tested too.
Skill lookup and IsItemStealable are stubbed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import EWRAM, UNICORN_ERROR, Gba  # noqa: E402

PRIORITY, SLOT, STEALABLE = 0x0803688C, 0x080368C0, 0x08016D38
ACTIVE_UNIT, THIEF, VICTIM = 0x03004690, EWRAM + 0x1000, EWRAM + 0x1100
VULNERARY, IRON_SWORD, WO_DAO, IRON_AXE = 0x6B, 0x01, 0x0C, 0x1F
LIST_POINTER = 0x080368B8


class AIStealPlusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()
        if "AIStealItemSlot" not in cls.syms:
            raise AssertionError("AI Steal+ is not in the built ROM")

    def machine(self, steal_plus, items=(), blocked=(), thief_items=1):
        from unicorn.arm_const import UC_ARM_REG_R1

        g = Gba(self.rom)
        g.stub(self.syms["SkillTester"], lambda gba: gba.set_args(int(steal_plus)))
        g.stub(STEALABLE, lambda gba: gba.set_args(
            int(gba.uc.reg_read(UC_ARM_REG_R1) not in blocked)))
        g.w32(ACTIVE_UNIT, THIEF)
        for i in range(5):
            g.w16(THIEF + 0x1E + 2 * i, 0x0101 if i < thief_items else 0)
            g.w16(VICTIM + 0x1E + 2 * i, (20 << 8 | items[i]) if i < len(items) else 0)
        return g

    def slot(self, steal_plus, items, **kwargs):
        g = self.machine(steal_plus, items, **kwargs)
        g.set_args(VICTIM)
        g.run(SLOT)
        return -1 if g.r0 & 0xFFFFFFFF == 0xFFFFFFFF else g.r0

    def priority(self, steal_plus, item):
        g = self.machine(steal_plus)
        g.set_args(item)
        g.run(PRIORITY)
        return g.r0 & 0xFF

    def test_vanilla_thief_takes_only_listed_items(self):
        self.assertEqual(self.priority(False, IRON_SWORD), 0xFF)
        self.assertLess(self.priority(False, VULNERARY), 0x40)
        self.assertEqual(self.slot(False, [IRON_SWORD, VULNERARY]), 1)

    def test_vanilla_thief_reports_no_priority_for_weapons(self):
        # the AI treats priority 0xFF as "do not steal", whatever slot comes back
        slot = self.slot(False, [IRON_SWORD, IRON_AXE])
        self.assertEqual(self.priority(False, [IRON_SWORD, IRON_AXE][slot]), 0xFF)

    def test_steal_plus_can_want_a_weapon(self):
        priority = self.priority(True, IRON_SWORD)
        self.assertGreaterEqual(priority, 0x40)
        self.assertLess(priority, 0xFF)

    def test_dearer_weapon_wins(self):
        self.assertLess(self.priority(True, WO_DAO), self.priority(True, IRON_SWORD))
        self.assertEqual(self.slot(True, [IRON_SWORD, WO_DAO]), 1)
        self.assertEqual(self.slot(True, [WO_DAO, IRON_SWORD]), 0)

    def test_listed_items_still_come_first(self):
        self.assertEqual(self.slot(True, [WO_DAO, VULNERARY]), 1)

    def test_unstealable_slots_are_skipped(self):
        self.assertEqual(self.slot(True, [WO_DAO, IRON_SWORD], blocked=(0,)), 1)
        self.assertEqual(self.slot(True, [WO_DAO], blocked=(0,)), -1)

    def test_full_thief_takes_nothing(self):
        self.assertEqual(self.slot(True, [IRON_SWORD], thief_items=5), -1)


if __name__ == "__main__":
    unittest.main()
