"""Semitransparent map menu and unit action menu.

Runs the menus' onInit and its per-frame child from the built ROM.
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

MAP_MENU, UNIT_MENU, SPAWN_PROC = 0x08B95AF4, 0x08B95AAC, 0x08004494
BLDCNT, EVA, EVB = 0x030028AC, 0x030028B4, 0x030028B5
PROC = 0x02024E68


class SeeThroughMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.hack = built_rom.load()  # FE7_Hack.gba

    def word(self, address):
        return struct.unpack_from("<I", self.hack, address - 0x08000000)[0]

    def open_menu(self, definition, blend=(0x3C02, 16, 0)):
        """Run onInit; returns the machine and the child it spawned."""
        g = Gba(self.hack)
        g.w16(BLDCNT, blend[0])
        g.w8(EVA, blend[1])
        g.w8(EVB, blend[2])
        spawned = []
        from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
        g.stub(SPAWN_PROC, lambda gba: spawned.append(
            (gba.uc.reg_read(UC_ARM_REG_R0), gba.uc.reg_read(UC_ARM_REG_R1))))
        g.set_args(PROC)
        g.run(self.word(definition + 0xC))
        return g, spawned

    def blend(self, g):
        return g.r16(BLDCNT), g.r8(EVA), g.r8(EVB)

    def test_both_menus_blend_the_window_layer(self):
        for definition in (MAP_MENU, UNIT_MENU):
            g, spawned = self.open_menu(definition)
            self.assertEqual(self.blend(g), (0x3C42, 11, 4))
            self.assertEqual([parent for _, parent in spawned], [PROC])

    def test_child_keeps_the_menu_blended_over_range_squares(self):
        g, [(script, _)] = self.open_menu(UNIT_MENU)
        command, _, loop = struct.unpack_from("<HHI", self.hack, script - 0x08000000)
        self.assertEqual(command, 3)  # repeat every frame
        g.w16(BLDCNT, 0x3844)  # what highlighting Attack sets
        g.w8(EVA, 10)
        g.w8(EVB, 6)
        g.run(loop)
        self.assertEqual(self.blend(g), (0x3846, 10, 6))

    def test_child_restores_the_menu_blend_once_squares_go(self):
        g, [(script, _)] = self.open_menu(UNIT_MENU)
        loop = struct.unpack_from("<I", self.hack, script - 0x08000000 + 4)[0]
        g.w16(BLDCNT, 0x3C02)
        g.run(loop)
        self.assertEqual(self.blend(g), (0x3C42, 11, 4))


if __name__ == "__main__":
    unittest.main()
