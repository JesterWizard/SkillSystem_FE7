"""No weapon experience for a weapon type the unit has no rank in.

Runs the built ROM's GetBattleNewWExp. Without this, Shadowgift and Lumina
units would earn a permanent rank by fighting with a borrowed weapon type.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import EWRAM, UNICORN_ERROR, Gba  # noqa: E402

GET_NEW_WEXP = 0x08029AFC
BATTLE_UNIT = 0x0203A3F0
CHARACTER, CLASS = EWRAM + 0x1000, EWRAM + 0x1100
SWORD = 0x01  # Iron Sword


class WeaponRankFixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba

    def new_wexp(self, current, rom=None):
        g = Gba(rom or self.rom)
        u = BATTLE_UNIT
        g.w32(u, CHARACTER)
        g.w32(u + 4, CLASS)
        g.w8(u + 0x0B, 1)  # player unit
        g.w8(u + 0x13, 20)  # alive
        g.w8(u + 0x28, current)  # sword exp
        g.w16(u + 0x48, SWORD)
        g.w32(u + 0x4C, 1)  # physical weapon
        g.w8(u + 0x50, 0)  # weapon type: sword
        g.w8(u + 0x52, 1)  # landed a hit
        g.w8(u + 0x7B, 1)  # multiplier
        g.set_args(u)
        g.run(GET_NEW_WEXP)
        return g.r0 - (1 << 32) if g.r0 & 0x80000000 else g.r0

    def test_ranked_unit_gains_as_before(self):
        clean = built_rom.CLEAN.read_bytes()
        for current in (1, 31, 180):
            with self.subTest(current=current):
                vanilla = self.new_wexp(current, clean)
                self.assertGreater(vanilla, current)
                self.assertEqual(self.new_wexp(current), vanilla)

    def test_unit_without_the_rank_gains_nothing(self):
        self.assertEqual(self.new_wexp(0), -1)


if __name__ == "__main__":
    unittest.main()
