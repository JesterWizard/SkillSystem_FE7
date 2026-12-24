"""Negative weapon weight and crit: signed getters and help box.

Runs GetItemWeight, GetItemCrit and the help box's weapon page (0x80828B0) in
the built ROM.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import UNICORN_ERROR, Gba  # noqa: E402

if not UNICORN_ERROR:
    from unicorn.arm_const import UC_ARM_REG_R0 as R0
    from unicorn.arm_const import UC_ARM_REG_R1 as R1
    from unicorn.arm_const import UC_ARM_REG_R3 as R3

WEIGHT, CRIT, HELP_BOX = 0x08017310, 0x08017328, 0x080828B0
CRIT_RATE = 0x08028D00
DRAW_STRING, DRAW_NUMBER, TEXT = 0x08005B18, 0x08005B3C, 0x0203E6B8
ITEM, SIZE = 1, 36
TEXT_GETTERS = (0x0801697C, 0x080168AC)  # rank and range strings


class NegativeStatsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.hack = built_rom.load()  # FE7_Hack.gba
        cls.items = struct.unpack_from("<I", cls.hack, 0x17324)[0]

    def rom_with(self, weight, crit):
        rom = bytearray(self.hack)
        row = self.items - 0x08000000 + SIZE * ITEM
        rom[row + 0x17] = weight & 0xFF
        rom[row + 0x18] = crit & 0xFF
        return bytes(rom)

    def test_getters_are_signed(self):
        for value in (-128, -1, 0, 1, 127):
            rom = self.rom_with(value, value)
            for getter in (WEIGHT, CRIT):
                g = Gba(rom)
                g.set_args(ITEM)
                g.run(getter)
                got = g.r0 - (1 << 32) if g.r0 >> 31 else g.r0
                self.assertEqual(got, value, hex(getter))

    def drawn(self, weight, crit):
        """(line, x, text) for everything the weight and crit columns draw."""
        g = Gba(self.rom_with(weight, crit))
        out = []

        def record(number):
            def fn(gba):
                text, x = gba.uc.reg_read(R0), gba.uc.reg_read(R1)
                if x >= 0x70:
                    what = str(gba.uc.reg_read(R3)) if number else "-"
                    out.append(((text - TEXT) // 8, x, what))
            return fn

        for address in TEXT_GETTERS:
            g.stub(address)
        g.stub(DRAW_STRING, record(False))
        g.stub(DRAW_NUMBER, record(True))
        g.set_args(ITEM)
        g.run(HELP_BOX)
        return out

    def test_positive_values_have_no_sign(self):
        self.assertEqual(self.drawn(5, 30), [(0, 0x8C, "5"), (1, 0x8C, "30")])
        self.assertEqual(self.drawn(0, 0), [(0, 0x8C, "0"), (1, 0x8C, "0")])

    def test_negative_values_get_a_sign_left_of_the_digits(self):
        self.assertEqual(self.drawn(-2, -15), [
            (0, 0x84, "-"), (0, 0x8C, "2"),
            (1, 0x7C, "-"), (1, 0x8C, "15"),
        ])

    def crit_rate(self, weapon, skill, bonus=False):
        g = Gba(self.rom_with(0, weapon))
        unit, character, klass = 0x02030000, 0x02031000, 0x02031100
        g.w32(unit, character)
        g.w32(unit + 4, klass)
        g.w32(klass + 0x28, 0x40 if bonus else 0)
        g.w8(unit + 0x15, skill)
        g.w16(unit + 0x48, ITEM)
        g.set_args(unit)
        g.run(CRIT_RATE)
        return g.r16(unit + 0x66)

    def test_crit_rate_never_goes_below_zero(self):
        self.assertEqual(self.crit_rate(-10, 6), 0)
        self.assertEqual(self.crit_rate(-3, 6), 0)
        self.assertEqual(self.crit_rate(-2, 6), 1)

    def test_crit_rate_is_otherwise_unchanged(self):
        self.assertEqual(self.crit_rate(30, 7), 33)
        # the build drops the class +15 (the Crit Up skill replaces it)
        self.assertEqual(self.crit_rate(30, 7, bonus=True), 33)


if __name__ == "__main__":
    unittest.main()
