"""The rally aura: scrolling colour over the rallied units' map sprites.

Runs the built ROM's routines under Unicorn with the engine's sprite upload,
sprite push, scroll, palette copy and BG sync stubbed. It proves which units
and registers are touched, not what the glow looks like.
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

PROCS = 0x02024E28
PROC = PROCS                    # first proc slot, so the real ProcFind sees it
LCD = 0x03002870
BG2_MAP = 0x02023C60
CAMERA = 0x0202BBC4
LYN, ALLY = 0x0202BD50, 0x0202BD98          # GetUnit(1), GetUnit(2)
PUT_SPRITE, REGISTER_SMS, SET_BG_POS = 0x08004388, 0x08024DEC, 0x08001D8C
PAL_COPY, BG_SYNC, CLOCK = 0x08001084, 0x08000FFC, 0x08000F14
PROC_START = 0x08004494
ITEM, DEFN = EWRAM + 0x22000, EWRAM + 0x23000


class RallyAuraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()

    def machine(self):
        g = Gba(self.rom)
        self.sprites, self.palettes = [], []

        def sprite(gba):
            from unicorn import arm_const as arm

            x, y, data, tile = (gba.uc.reg_read(getattr(arm, f"UC_ARM_REG_R{i}"))
                                for i in range(4))
            attrs = struct.unpack("<4H", gba.uc.mem_read(data, 8))
            self.sprites.append((x, y, attrs[1], attrs[2], tile))

        g.stub(PUT_SPRITE, sprite)
        g.stub(REGISTER_SMS, lambda gba: gba.set_args(0x40))
        g.stub(SET_BG_POS, None)
        g.stub(CLOCK, lambda gba: gba.set_args(0))
        g.stub(BG_SYNC, None)
        g.stub(PAL_COPY, lambda gba: self.palettes.append((gba.r0, gba.r1)))
        g.w32(PROC, self.syms["MapAuraFxProc"])
        for i, unit in enumerate((LYN, ALLY)):
            g.w32(unit, 0x08BDCE4C)         # any character data
            g.w32(unit + 4, 0x08BE015C)     # any class data
            g.w8(unit + 0x0B, i + 1)
            g.w8(unit + 0x10, 5 + i)
            g.w8(unit + 0x11, 4)
        return g

    def call(self, g, name, *args):
        g.set_args(*args)
        g.run(self.syms[name])
        return g.r0

    def units(self, g):
        return list(bytes(g.uc.mem_read(PROC + 0x34, 16)))

    def regs(self, g):
        return (g.r16(LCD), g.r16(LCD + 0x14), g.r16(LCD + 0x36),
                g.r16(LCD + 0x3C), g.r16(LCD + 0x44))

    def start(self, g):
        g.w16(LCD, 0x1F00)
        g.w16(LCD + 0x14, 0x0E02)
        g.w16(LCD + 0x36, 0x313F)
        g.w16(LCD + 0x3C, 0x3844)
        g.w16(LCD + 0x44, 0x060A)
        before = self.regs(g)
        self.call(g, "MapAuraFx_OnInit", PROC)
        return before

    def test_start_windows_bg2_over_the_sprites(self):
        g = self.machine()
        self.start(g)
        self.assertEqual(self.regs(g), (0x9F00, 0x0E01, 0x3F1B, 0x1044, 0x1004))
        self.assertEqual(self.units(g), [0] * 16)
        # 2x4 pattern of tiles 0x2C0.., palette 3
        self.assertEqual([g.r16(BG2_MAP + 2 * i) for i in range(3)], [0x32C0, 0x32C1, 0x32C0])
        self.assertEqual(g.r16(BG2_MAP + 64), 0x32C2)

    def test_end_puts_everything_back(self):
        g = self.machine()
        before = self.start(g)
        self.palettes.clear()
        self.call(g, "MapAuraFx_OnEnd", PROC)
        self.assertEqual(self.regs(g), before)
        self.assertEqual(self.palettes, [(PROC + 0x44, 0x60)])
        self.assertEqual(bytes(g.uc.mem_read(BG2_MAP, 0x800)), bytes(0x800))

    def test_one_window_sprite_per_added_unit(self):
        g = self.machine()
        self.start(g)
        self.call(g, "AddMapAuraFxUnit", ALLY)
        self.call(g, "AddMapAuraFxUnit", LYN)
        self.assertEqual(self.units(g)[:3], [2, 1, 0])
        g.w16(CAMERA, 16)
        self.sprites.clear()
        self.call(g, "MapAuraFx_OnLoop", PROC)
        self.assertEqual(len(self.sprites), 2)
        for x, y, attr0, attr1, tile in self.sprites:
            self.assertEqual(attr0 & 0x0C00, 0x0800)  # OBJ window
            self.assertEqual(tile, 0xC0)
        # map (6,4) with the camera one tile right; tall and wide sprites shift
        x, y, attr0, attr1, _ = self.sprites[0]
        shift_x = {0x8000: -8 if not attr0 & 0x8000 else 0, 0x4000: 0}[attr1 & 0xC000]
        self.assertEqual(x, 6 * 16 - 16 + shift_x)

    def test_offscreen_unit_is_skipped(self):
        g = self.machine()
        self.start(g)
        self.call(g, "AddMapAuraFxUnit", LYN)
        g.w16(CAMERA, 400)
        self.sprites.clear()
        self.call(g, "MapAuraFx_OnLoop", PROC)
        self.assertEqual(self.sprites, [])

    def test_blend_and_speed_reach_the_running_proc(self):
        g = self.machine()
        self.call(g, "SetMapAuraFxBlend", 12)
        self.call(g, "SetMapAuraFxSpeed", 32)
        self.assertEqual((g.r32(PROC + 0x2C), g.r32(PROC + 0x30)), (12, 32))
        g.w32(PROC, 0)
        self.call(g, "SetMapAuraFxBlend", 1)  # no proc: nothing written
        self.assertEqual(g.r32(PROC + 0x2C), 12)

    def hover_colour(self, command):
        g = self.machine()
        g.w32(PROC, 0)          # no aura yet

        def start(gba):
            gba.w32(PROC, gba.r0)
            gba.set_args(PROC)

        g.stub(PROC_START, start)
        g.stub(self.syms["SkillTester"], lambda gba: gba.set_args(0))
        g.w32(ITEM + 0x30, DEFN)
        g.w8(DEFN + 9, command)
        g.w32(0x03004690, LYN)
        self.call(g, "RallyCommandSwitchIn", PROC + 0x6C, ITEM)
        self.assertIn(1, self.units(g))  # the rallier glows too
        return self.palettes[-1][0]

    def test_hover_uses_the_command_colour(self):
        table = self.syms["RallyFxPaletteLookup"] & built_rom.ROM_ADDR_MASK
        colours = struct.unpack_from("<9I", self.rom, table)
        self.assertEqual(self.hover_colour(0x68), colours[0])   # Str
        self.assertEqual(self.hover_colour(0x6F), colours[7])   # Spectrum
        self.assertEqual(self.hover_colour(0x7E), colours[8])   # Mag

    def test_cast_hands_its_rally_bits_to_the_flash(self):
        g = self.machine()
        started = []
        from unicorn import UC_HOOK_CODE
        from unicorn import arm_const as arm

        def fake_start(uc, address, size, _):
            # StartRallyFx reaches ProcStart through a plain bx, not a blh
            if address == PROC_START:
                started.append(uc.reg_read(arm.UC_ARM_REG_R0))
                uc.reg_write(arm.UC_ARM_REG_R0, PROC + 0x6C)
                uc.reg_write(arm.UC_ARM_REG_PC, uc.reg_read(arm.UC_ARM_REG_LR))

        g.uc.hook_add(UC_HOOK_CODE, fake_start)
        self.call(g, "StartRallyFx", 0x21)
        self.assertEqual(started, [self.syms["RallyFxProc"]])
        self.assertEqual(g.r32(PROC + 0x6C + 0x30), 0x21)


if __name__ == "__main__":
    unittest.main()
