"""Capture limits the Attack menus to range 1, and backing out forgets it.

Runs the built ROM's hook code. The vanilla routines the hooks call are
stubbed, so this proves which one gets called and where the hook returns.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import EWRAM, IWRAM, UNICORN_ERROR, Gba  # noqa: E402

CAN_USE, MIN_RANGE, TARGETS, CLEAR_BG = 0x080161A4, 0x0801736C, 0x08023C58, 0x0804A040
ACTIVE_UNIT = 0x03004690
UNIT = EWRAM + 0x1000
CAPTURING = 0x40000000


class CaptureMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()

    def hook(self, site):
        self.assertEqual(self.rom[site : site + 4], bytes.fromhex("004b1847"))
        return struct.unpack_from("<I", self.rom, site + 4)[0] & ~1

    def run_to(self, entry, stops, state, regs, min_range=1, usable=1):
        from unicorn import UC_HOOK_CODE
        from unicorn import arm_const as arm

        g = Gba(self.rom)
        calls = []

        def stub(address, name, result=None):
            def fn(gba):
                calls.append(name)
                if result is not None:
                    gba.set_args(result)

            g.stub(address, fn)

        stub(CAN_USE, "can_use", usable)
        stub(MIN_RANGE, "min_range", min_range)
        stub(TARGETS, "all_targets")
        stub(CLEAR_BG, "clear")
        stub(self.syms["Fill_Capture_Range_Map"], "capture_targets")
        g.w32(ACTIVE_UNIT, UNIT)
        g.w32(UNIT + 0x0C, state)
        g.w16(UNIT + 0x1E, 0x1401)
        for name, value in regs.items():
            g.uc.reg_write(getattr(arm, f"UC_ARM_REG_{name.upper()}"), value)
        g.uc.reg_write(arm.UC_ARM_REG_SP, IWRAM + 0x7F00)
        reached = []

        def stop(uc, address, size, _):
            if address in stops:
                reached.append(address)
                uc.emu_stop()

        g.uc.hook_add(UC_HOOK_CODE, stop)
        g.uc.emu_start(entry | 1, 0, count=5000)
        return reached, calls, g

    def weapon_row(self, state, **kwargs):
        reached, calls, _ = self.run_to(
            self.hook(0x21BC4), (0x08021BDA, 0x08021BEC), state, {"r4": 0x1401, "r5": ACTIVE_UNIT}, **kwargs
        )
        return reached[0], calls

    def test_weapon_list(self):
        listed, refused = 0x08021BDA, 0x08021BEC
        self.assertEqual(self.weapon_row(0), (listed, ["can_use", "all_targets"]))
        self.assertEqual(self.weapon_row(0, min_range=2), (listed, ["can_use", "all_targets"]))
        self.assertEqual(self.weapon_row(0, usable=0), (refused, ["can_use"]))
        self.assertEqual(self.weapon_row(CAPTURING), (listed, ["can_use", "min_range", "capture_targets"]))
        self.assertEqual(self.weapon_row(CAPTURING, min_range=2), (refused, ["can_use", "min_range"]))

    def test_target_list(self):
        def picked(state):
            reached, calls, g = self.run_to(
                self.hook(0x21C0C), (0x08021C14, 0x08021C18), state, {"r4": ACTIVE_UNIT}
            )
            return reached[0], calls, g

        address, calls, g = picked(0)
        self.assertEqual((address, calls), (0x08021C14, ["clear"]))
        self.assertEqual((g.r0, g.r1), (UNIT, 0x1401))
        self.assertEqual(picked(CAPTURING)[:2], (0x08021C18, ["clear", "capture_targets"]))

    def test_plain_attack_forgets_capture(self):
        needle = struct.pack("<I", self.syms["Attack_Clear_Capture"] | 1)
        for label in ("UnitMenuAttack", "UnitMenuAttackB"):
            at = (self.syms[label] & ~1) - 0x08000000
            self.assertEqual(self.rom[at + 0x14 : at + 0x18], needle, label)
        reached, _, g = self.run_to(
            self.syms["Attack_Clear_Capture"] & ~1, (0x08021A3C,), CAPTURING | 0x400001, {"r0": 11, "r1": 22}
        )
        self.assertEqual(reached, [0x08021A3C])
        self.assertEqual(g.r32(UNIT + 0x0C), 0x400001)
        self.assertEqual((g.r0, g.r1), (11, 22))


if __name__ == "__main__":
    unittest.main()
