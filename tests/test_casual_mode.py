"""Casual mode: a fallen player unit retreats and returns next chapter.

Runs the death and chapter cleanup routines in the built ROM, with the game's
own unit lookup.  The support reset is stubbed; the cleanup is run up to the
point where it rejoins the vanilla routine.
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

KILL_UNIT, CLEANUP, RESUME = 0x08017E90, 0x0807A8B8, 0x0807A8DA
CLEAR_SUPPORTS = 0x08026844
PLAYER, PLAYER2, ENEMY = 0x0202BD50, 0x0202BD98, 0x0202CEC0
CHARS = EWRAM + 0x30000
HIDDEN, DEAD, BENCHED, WAS_BENCHED = 1, 4, 8, 0x200000
FLAG = 0x66
PERMANENT_FLAGS = 0x03004AD0


class CasualModeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()
        if "CasualModeSetting" not in cls.syms:
            raise AssertionError("Casual mode is not in the built ROM")

    def machine(self, setting):
        g = Gba(self.rom)
        address = self.syms["CasualModeSetting"]
        g.w32(address | 0x08000000, setting)
        return g

    def unit(self, g, address, index, state=0, hp=0):
        g.w32(address, CHARS + index * 0x10)
        g.w8(address + 0xB, index)
        g.w32(address + 0xC, state)
        g.w8(address + 0x13, hp)

    def kill(self, setting, *, index=1, flag_set=False):
        g = self.machine(setting)
        if flag_set:
            g.set_args(FLAG)
            g.run(0x080798E4)  # SetFlag
        supports = []
        g.stub(CLEAR_SUPPORTS, lambda gba: supports.append(gba.r0))
        address = PLAYER if index < 0x40 else ENEMY
        self.unit(g, address, index)
        g.set_args(address)
        g.run(KILL_UNIT)
        return g.r32(address), g.r32(address + 0xC), supports

    def test_off_kills_as_before(self):
        _, state, supports = self.kill(0)
        self.assertEqual(state, HIDDEN | DEAD)
        self.assertEqual(supports, [PLAYER])

    def test_always_on_retreats_and_keeps_supports(self):
        _, state, supports = self.kill(1)
        self.assertEqual(state, HIDDEN | BENCHED)
        self.assertEqual(supports, [])

    def test_flag_setting_follows_the_flag(self):
        self.assertEqual(self.kill(FLAG)[1], HIDDEN | DEAD)
        self.assertEqual(self.kill(FLAG, flag_set=True)[1], HIDDEN | BENCHED)

    def test_enemies_are_removed_either_way(self):
        for setting in (0, 1):
            self.assertEqual(self.kill(setting, index=0x81)[0], 0)

    def cleanup(self, state, hp):
        g = self.machine(1)
        self.unit(g, PLAYER, 1, state, hp)

        def stop(uc, address, size, _user):
            if address == RESUME:
                uc.emu_stop()

        g.uc.hook_add(UC_HOOK_CODE, stop)
        g.run(CLEANUP)
        return g.r32(PLAYER + 0xC)

    def test_retreated_unit_is_unbenched(self):
        self.assertEqual(
            self.cleanup(HIDDEN | BENCHED | WAS_BENCHED, 0), HIDDEN)

    def test_benched_unit_with_hp_stays_benched(self):
        state = HIDDEN | BENCHED | WAS_BENCHED
        self.assertEqual(self.cleanup(state, 1), state)

    def test_dead_unit_stays_dead(self):
        state = HIDDEN | DEAD | BENCHED
        self.assertEqual(self.cleanup(state, 0), state)


if __name__ == "__main__":
    unittest.main()
