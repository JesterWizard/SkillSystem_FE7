"""Press A on an enemy in red range to walk to the end of the movement arrow.

Runs the "may the unit move here" check (0x801CEF4) in the built ROM.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import UNICORN_ERROR, Gba  # noqa: E402

MOVE_CHECK = 0x0801CEF4
MAP_UNIT, MAP_MOVE, MAP_RANGE = 0x0202E3DC, 0x0202E3E4, 0x0202E3E8
ACTIVE, UNIT, ORIGIN = 0x03004690, 0x0202BD50, 0x0202BD48
ARROW = 0x0203A878
CANTO = 0x40
ME, ALLY, ENEMY = 1, 2, 0x81
TARGET, END = (10, 7), (11, 7)


class MoveOntoEnemyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba

    def check(self, tile=TARGET, *, there=ENEMY, red=1, move=0xFF, end=END,
              end_unit=0, state=0, length=2):
        g = Gba(self.rom)
        for n, (pointer, fill) in enumerate(((MAP_UNIT, 0), (MAP_MOVE, 0xFF),
                                             (MAP_RANGE, 0))):
            table = 0x02030000 + n * 0x1000
            g.w32(pointer, table)
            for y in range(20):
                g.w32(table + 4 * y, table + 0x100 + 32 * y)
                for x in range(32):
                    g.w8(table + 0x100 + 32 * y + x, fill)

        def put(pointer, pos, value):
            g.w8(g.r32(g.r32(pointer) + 4 * pos[1]) + pos[0], value)

        put(MAP_UNIT, tile, there)
        put(MAP_MOVE, tile, move)
        put(MAP_RANGE, tile, red)
        if end != tile:
            put(MAP_UNIT, end, end_unit)
        g.w32(ACTIVE, UNIT)
        g.w8(UNIT + 0xB, ME)
        g.w32(UNIT + 0xC, state)
        g.w16(ORIGIN, 13)
        g.w16(ORIGIN + 2, 7)
        g.w8(ARROW + 0x2C, length)
        g.w8(ARROW + 0x2D + length, end[0])
        g.w8(ARROW + 0x41 + length, end[1])
        g.set_args(*tile)
        g.run(MOVE_CHECK)
        return g.r0

    def test_enemy_in_red_range_moves(self):
        self.assertEqual(self.check(), 1)

    def test_enemy_out_of_range_buzzes(self):
        self.assertEqual(self.check(red=0), 0)

    def test_ally_buzzes(self):
        self.assertEqual(self.check(there=ALLY), 0)

    def test_no_second_attack_on_canto(self):
        self.assertEqual(self.check(state=CANTO), 0)

    def test_arrow_ending_on_a_passed_ally_buzzes(self):
        self.assertEqual(self.check(end_unit=ALLY), 0)

    def test_arrow_that_never_left_the_unit(self):
        self.assertEqual(self.check(end=(13, 7), length=0), 1)

    def test_empty_tiles_are_unchanged(self):
        self.assertEqual(self.check(there=0, move=5), 1)
        self.assertEqual(self.check(there=0, move=0x77), 1)
        self.assertEqual(self.check(there=0, move=0x78), 0)


if __name__ == "__main__":
    unittest.main()
