"""Lull Mov: after combat the holder ends Rally Mov on the foe.

Runs the routine in the built ROM with the game's own unit lookup and BWL.
Skill lookup is stubbed.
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

BWL_GET_ENTRY = 0x080A0550
PLAYER, ENEMY, TARGET = 0x0202BD50, 0x0202CEC0, 0x0203A470
CHARS = EWRAM + 0x30000
MOV, STR = 0x40, 0x01


class LullMovTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()
        if "LullMov" not in cls.syms:
            raise AssertionError("Lull Mov is not in the built ROM")

    def entry(self, g, pid):
        g.set_args(pid)
        g.run(BWL_GET_ENTRY)
        return g.r0

    def fight(self, holders=(), *, attacker_hp=10, defender_hp=10, defender=True):
        """Rally bytes of (attacker, defender) after the fight."""
        g = Gba(self.rom)
        for unit, pid, index, hp in ((PLAYER, 1, 1, attacker_hp),
                                     (ENEMY, 2, 0x81, defender_hp)):
            g.w32(unit, CHARS + pid * 0x10)
            g.w8(CHARS + pid * 0x10 + 4, pid)
            g.w8(unit + 0xB, index)
            g.w8(unit + 0x13, hp)
        g.w8(TARGET + 0xB, 0x81)
        looked_up = {"attacker": PLAYER, "defender": TARGET}
        g.stub(self.syms["SkillTester"], lambda gba: gba.set_args(
            int(gba.r0 in [looked_up[h] for h in holders])))
        entries = [self.entry(g, 1), self.entry(g, 2)]
        for address in entries:
            g.w8(address + 0xF, MOV | STR)
        g.set_args(PLAYER, TARGET if defender else 0)
        g.run(self.syms["LullMov"])
        return tuple(g.r8(address + 0xF) for address in entries)

    def test_attacker_ends_the_defenders_rally_mov(self):
        self.assertEqual(self.fight(("attacker",)), (MOV | STR, STR))

    def test_defender_ends_the_attackers_rally_mov(self):
        self.assertEqual(self.fight(("defender",)), (STR, MOV | STR))

    def test_nothing_without_the_skill(self):
        self.assertEqual(self.fight(), (MOV | STR, MOV | STR))

    def test_a_fallen_holder_does_nothing(self):
        self.assertEqual(self.fight(("attacker",), attacker_hp=0), (MOV | STR, MOV | STR))
        self.assertEqual(self.fight(("defender",), defender_hp=0), (MOV | STR, MOV | STR))

    def test_nothing_outside_combat(self):
        self.assertEqual(self.fight(("attacker",), defender=False), (MOV | STR, MOV | STR))

    def test_runs_after_combat_before_canto(self):
        def pointer(name):
            return struct.pack("<I", self.syms[name])

        start = self.rom.find(pointer("LullMov"))
        self.assertNotEqual(start, -1)
        self.assertEqual(self.rom[start - 4:start], pointer("GrislyWound"))
        self.assertEqual(self.rom[start + 4:start + 8], pointer("Canto"))


if __name__ == "__main__":
    unittest.main()
