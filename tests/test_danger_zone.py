"""Danger zone: Select on the map shows every enemy's attack range.

Runs the Select hook in the built ROM.  Proc_Goto and the two vanilla calls are
stubbed, so these tests cover the branch taken and the state written, not the
drawing.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import EWRAM, UNICORN_ERROR, Gba  # noqa: E402

if not UNICORN_ERROR:
    from unicorn import UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_R6

HOOK = 0x0801C3CC
PROC_GOTO, HIDE_WINDOWS, SHOW_ALL = 0x08004720, 0x08085C7C, 0x0801C65C
INFO_TOGGLE, NOT_SELECT, DONE = 0x0801C3D4, 0x0801C43C, 0x0801C498
P_KEYS, PLAY_STATUS, BM_STATUS = 0x08B857F8, 0x0202BBF8, 0x0202BBB8
MAP_UNIT, ACTIVE_UNIT, MOVE_ORIGIN = 0x0202E3DC, 0x03004690, 0x0202BD48
ROWS, ROW = EWRAM + 0x30000, EWRAM + 0x30100
A, SELECT = 1, 4
PROC, STALE = 0x02024E20, 0x0202BD50


class DangerZoneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba

    def word(self, addr):
        return struct.unpack_from("<I", self.rom, addr - 0x08000000)[0]

    def press(self, key, *, lyn_mode=False, hard=False, on_unit=False):
        """Run the hook; return (machine, address it came back to, gotos)."""
        g = Gba(self.rom)
        keys = self.word(P_KEYS)  # the game's key state struct, in RAM
        g.w16(keys + 8, key)
        g.w8(PLAY_STATUS + 0x1B, 1 if lyn_mode else 2)
        g.w8(PLAY_STATUS + 0x14, 0x40 if hard else 0)
        g.w16(BM_STATUS + 0x14, 3)  # cursor x
        g.w16(BM_STATUS + 0x16, 2)  # cursor y
        g.w32(MAP_UNIT, ROWS)
        g.w32(ROWS + 2 * 4, ROW)
        g.w8(ROW + 3, 1 if on_unit else 0)
        g.w32(ACTIVE_UNIT, STALE)
        g.w8(BM_STATUS + 0x3E, 1)
        gotos, ended = [], []
        g.stub(PROC_GOTO, lambda gba: gotos.append((gba.r0, gba.r1)))
        def leave(uc, address, size, _user):
            if address in (INFO_TOGGLE, NOT_SELECT, DONE):
                ended.append(address)
                uc.emu_stop()

        g.uc.hook_add(UC_HOOK_CODE, leave)
        g.uc.reg_write(UC_ARM_REG_R6, PROC)
        g.run(HOOK)
        return g, ended[0], gotos

    def assert_shown(self, result):
        g, back, gotos = result
        self.assertEqual(back, DONE)
        self.assertEqual(gotos, [(PROC, 0xC)])
        self.assertEqual(g.r32(ACTIVE_UNIT), 0)
        self.assertEqual(g.r8(BM_STATUS + 0x3E), 0)
        self.assertEqual(g.r32(MOVE_ORIGIN), 0xFFFFFFFF)

    def test_select_shows_all_ranges(self):
        self.assert_shown(self.press(SELECT))
        self.assert_shown(self.press(SELECT, on_unit=True))

    def test_other_keys_fall_through_to_the_start_check(self):
        g, back, gotos = self.press(A)
        self.assertEqual((back, gotos), (NOT_SELECT, []))
        self.assertEqual(g.r32(ACTIVE_UNIT), STALE)

    def test_lyn_normal_keeps_info_toggle_over_a_unit(self):
        g, back, gotos = self.press(SELECT, lyn_mode=True, on_unit=True)
        self.assertEqual((back, gotos), (INFO_TOGGLE, []))
        self.assertEqual(g.r32(ACTIVE_UNIT), STALE)

    def test_lyn_normal_empty_tile_shows_ranges(self):
        self.assert_shown(self.press(SELECT, lyn_mode=True))

    def test_lyn_hard_shows_ranges_over_a_unit(self):
        self.assert_shown(self.press(SELECT, lyn_mode=True, hard=True, on_unit=True))

    def test_range_state_closes_windows_before_drawing(self):
        g = Gba(self.rom)
        order = []
        g.stub(HIDE_WINDOWS, lambda gba: order.append("hide"))
        g.stub(SHOW_ALL, lambda gba: order.append(("show", gba.r0)))
        g.set_args(PROC)
        g.run(self.word(0x08B93540) & ~1)
        self.assertEqual(order, ["hide", ("show", PROC)])

    def test_select_also_closes_the_range_view(self):
        # movs r0,#6 (B | Select) on the close check of the range view loop
        self.assertEqual(self.rom[0x1C74A:0x1C74C], b"\x06\x20")


if __name__ == "__main__":
    unittest.main()
