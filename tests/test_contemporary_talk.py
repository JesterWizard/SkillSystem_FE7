"""Talk and Support leave the unit able to act.

Runs the player phase's "after the action" call from the built ROM.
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

SCRIPT_CALL, AFTER_ACTION = 0x08B93480, 0x0801CC90
ACTIVE, ACTION, TAKEN = 0x03004690, 0x0203A85C + 0x11, 0x0202BBB8 + 0x3D
UNIT, PROC = 0x0202BD50, 0x02024E68
PROC_GOTO, START_MU, REFRESH_MAPS = 0x08004720, 0x0806BAF0, 0x08019ABC
OTHER_CALLS = (0x08019504, 0x08025724, 0x08026574, 0x0806CCB8)
TALK, SUPPORT, WAIT, ATTACK, TRADE = 0x0C, 0x0D, 1, 2, 9
HIDDEN, DONE, DEAD = 1, 2, 4


class ContemporaryTalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.hack = built_rom.load()  # FE7_Hack.gba

    def after(self, action, *, unit=1, state=HIDDEN, taken=0):
        from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
        g = Gba(self.hack)
        g.w32(ACTIVE, UNIT)
        g.w8(UNIT + 0xB, unit)
        g.w32(UNIT + 0xC, state)
        g.w8(ACTION, action)
        g.w8(TAKEN, taken)
        calls = []

        def record(name):
            return lambda gba: calls.append(
                (name, gba.uc.reg_read(UC_ARM_REG_R0),
                 gba.uc.reg_read(UC_ARM_REG_R1)))

        g.stub(AFTER_ACTION, record("vanilla"))
        g.stub(PROC_GOTO, record("goto"))
        g.stub(START_MU, record("mu"))
        g.stub(REFRESH_MAPS, record("maps"))
        for address in OTHER_CALLS:
            g.stub(address)
        entry = struct.unpack_from("<I", self.hack, SCRIPT_CALL - 0x08000000)[0]
        g.set_args(PROC)
        g.run(entry)
        return g, {name: (r0, r1) for name, r0, r1 in calls}

    def test_talk_and_support_reopen_the_unit_menu(self):
        for action in (TALK, SUPPORT):
            g, calls = self.after(action, state=HIDDEN | DONE, taken=2)
            self.assertEqual(calls["goto"], (PROC, 2))
            self.assertEqual(calls["mu"][0], UNIT)
            self.assertNotIn("vanilla", calls)
            self.assertEqual(g.r8(ACTION), 0)
            self.assertEqual(g.r8(TAKEN), 3)  # B now ends the turn
            self.assertEqual(g.r32(UNIT + 0xC), 0)

    def test_other_actions_are_unchanged(self):
        for action in (WAIT, ATTACK, TRADE):
            g, calls = self.after(action)
            self.assertEqual(list(calls), ["vanilla"])
            self.assertEqual(calls["vanilla"][0], PROC)
            self.assertEqual((g.r8(ACTION), g.r8(TAKEN)), (action, 0))

    def test_enemies_and_dead_units_are_unchanged(self):
        self.assertEqual(list(self.after(TALK, unit=0x81)[1]), ["vanilla"])
        self.assertEqual(list(self.after(TALK, state=DEAD)[1]), ["vanilla"])


if __name__ == "__main__":
    unittest.main()
