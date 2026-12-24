"""Hit, damage, crit and attack speed on the map combat boxes.

Runs the box hook in the built ROM with the game's own number drawing.  The
graphics uploads are stubbed, so these tests read the tilemap, not the screen.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import (  # noqa: E402
    EWRAM, IWRAM, RETURN_MAGIC, UNICORN_ERROR, Gba,
)

if not UNICORN_ERROR:
    from unicorn.arm_const import UC_ARM_REG_R7

HOOK = 0x0806FD2C
MAP_ANIM, ACTION = 0x0203E0FC, 0x0203A85C
ACTOR, TARGET = 0x0203A3F0, 0x0203A470
BG0 = 0x02022C60
UPLOADS = (0x08001398, 0x08013168, 0x08001084, 0x08000FFC, 0x0806F4FC)
ARGS, STACK = EWRAM + 0x30000, IWRAM + 0x7E00
BOX_X, BOX_Y = 2, 3
DIGIT_0, NAME = 0x5020, 0x30A0
STAFF = 3


class BattleStatsBoxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba

    def draw(self, *, box=0, count=2, action=2, defense=4):
        g = Gba(self.rom)
        for address in UPLOADS:
            g.stub(address, lambda gba: gba.set_args(0))
        # attack, defense, attack speed, effective hit, effective crit
        for unit, stats in ((ACTOR, (12, 5, 9, 100, 3)),
                            (TARGET, (8, defense, 2, 0, 0))):
            for offset, value in zip((0x5A, 0x5C, 0x5E, 0x64, 0x6A), stats):
                g.w16(unit + offset, value)
        for index, unit in enumerate((ACTOR, TARGET)):
            entry = MAP_ANIM + index * 20
            g.w32(entry, unit)
            g.w8(entry + 0x10, BOX_X)
            g.w8(entry + 0x11, BOX_Y)
        g.w8(MAP_ANIM + 0x5E, count)
        g.w8(ACTION + 0x11, action)
        g.w32(ARGS + 4, box)
        g.uc.reg_write(UC_ARM_REG_R7, ARGS)
        g.w32(STACK + 0x14, RETURN_MAGIC | 1)  # return address of the epilogue
        g.run(HOOK, sp=STACK)
        return g

    def cells(self, g, x, y, width):
        base = BG0 + ((BOX_Y + y) * 32 + BOX_X + x) * 2
        return [g.r16(base + i * 2) for i in range(width)]

    def number(self, g, right, y, width):
        text = ""
        for tile in self.cells(g, right - width + 1, y, width):
            text += str(tile - DIGIT_0) if tile else " "
        return text

    def stats(self, g):
        return (self.number(g, 5, 4, 3), self.number(g, 10, 4, 2),
                self.number(g, 5, 5, 3), self.number(g, 10, 5, 2))

    def test_attacker_box(self):
        g = self.draw(box=0)
        self.assertEqual(self.stats(g), ("100", " 8", "  3", " 9"))
        self.assertEqual(self.cells(g, 1, 4, 2), [NAME, NAME + 1])
        self.assertEqual(self.cells(g, 6, 5, 3), [NAME + 7, NAME + 8, NAME + 9])

    def test_target_box_uses_the_other_units_defense(self):
        g = self.draw(box=1)
        self.assertEqual(self.stats(g), ("  0", " 3", "  0", " 2"))

    def test_damage_does_not_go_below_zero(self):
        g = self.draw(box=0, defense=20)
        self.assertEqual(self.number(g, 10, 4, 2), " 0")

    def test_staff_shows_names_without_numbers(self):
        g = self.draw(action=STAFF)
        self.assertEqual(self.stats(g), ("   ", "  ", "   ", "  "))
        self.assertEqual(self.cells(g, 1, 4, 2), [NAME, NAME + 1])

    def test_single_box_is_left_alone(self):
        g = self.draw(count=1)
        for y in (4, 5):
            self.assertEqual(self.cells(g, 0, y, 12), [0] * 12)


if __name__ == "__main__":
    unittest.main()
