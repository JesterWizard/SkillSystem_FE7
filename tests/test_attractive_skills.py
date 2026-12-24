"""Awestruck, Admirer (Thighdeology) and Envious (Thotslayer), from the built ROM.

Skill and aura lookups are stubbed; the map and unit lookup are the game's own.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import EWRAM, UNICORN_ERROR, Gba  # noqa: E402

HOLDER, FOE = 0x0202BD50, 0x0202CEC0     # units 1 and 0x81
ACTION, MAP_SIZE, UNIT_MAP = 0x0203A85C, 0x0202E3D8, 0x0202E3DC
ROWS, TILES = EWRAM + 0x30000, EWRAM + 0x31000
CLASS = EWRAM + 0x32000
ATK, HIT, CRIT = 0x5A, 0x60, 0x66
WAITED = 0x02


class AttractiveSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()

    def machine(self, skilled):
        """skilled: addresses of the units for which SkillTester says yes."""
        g = Gba(self.rom)
        g.stub(self.syms["SkillTester"], lambda gba: gba.set_args(int(gba.r0 in skilled)))
        return g

    # -- during battle ---------------------------------------------------
    def stat(self, name, offset, skilled, start=80, live=True):
        g = self.machine(skilled)
        g.w32(FOE + 4, CLASS if live else 0)
        g.w16(HOLDER + offset, start)
        g.set_args(HOLDER, FOE)
        g.run(self.syms[name])
        return g.r16(HOLDER + offset)

    def test_awestruck_loses_50_hit_against_attractive(self):
        self.assertEqual(self.stat("Awestruck", HIT, (HOLDER, FOE)), 30)
        self.assertEqual(self.stat("Awestruck", HIT, (HOLDER, FOE), start=49), 0)
        self.assertEqual(self.stat("Awestruck", HIT, (HOLDER,)), 80)
        self.assertEqual(self.stat("Awestruck", HIT, (FOE,)), 80)
        self.assertEqual(self.stat("Awestruck", HIT, (HOLDER, FOE), live=False), 80)

    def test_envious_crit(self):
        self.assertEqual(self.stat("Thotslayer", CRIT, (HOLDER, FOE), start=5), 20)
        self.assertEqual(self.stat("Thotslayer", CRIT, (HOLDER,), start=5), 5)

    def test_admirer_attack_and_hit(self):
        for near, expected in ((1, (12, 100)), (0, (10, 80))):
            g = self.machine((HOLDER,))
            g.stub(self.syms["NewAuraSkillCheck"], lambda gba: gba.set_args(near))
            g.w16(HOLDER + ATK, 10)
            g.w16(HOLDER + HIT, 80)
            g.set_args(HOLDER, FOE)
            g.run(self.syms["Thighdeology"])
            self.assertEqual((g.r16(HOLDER + ATK), g.r16(HOLDER + HIT)), expected)

    # -- after battle ----------------------------------------------------
    def state_after(self, *, foe_at=(3, 2), holder_at=(2, 2), attractive=True,
                    skill=True, action=2, hp=10, foe_hp=10, state=WAITED,
                    index=1, actor=None):
        skilled = [HOLDER] if skill else []
        if attractive:
            skilled.append(FOE)
        g = self.machine(skilled)
        for unit, ident, at, life in ((HOLDER, index, holder_at, hp),
                                      (FOE, 0x81, foe_at, foe_hp)):
            g.w32(unit, CLASS)
            g.w8(unit + 0xB, ident)
            g.w8(unit + 0x10, at[0])
            g.w8(unit + 0x11, at[1])
            g.w8(unit + 0x13, life)
        g.w32(HOLDER + 0xC, state)
        g.w8(ACTION + 0xC, index if actor is None else actor)
        g.w8(ACTION + 0x11, action)
        g.w16(MAP_SIZE, 6)
        g.w16(MAP_SIZE + 2, 6)
        g.w32(UNIT_MAP, ROWS)
        for y in range(6):
            g.w32(ROWS + 4 * y, TILES + 6 * y)
        g.w8(TILES + 6 * foe_at[1] + foe_at[0], 0x81)
        g.set_args(HOLDER)
        g.run(self.syms["AwestruckMove"])
        return g.r32(HOLDER + 0xC)

    def test_attacking_next_to_attractive_acts_again(self):
        for foe_at in ((1, 2), (3, 2), (2, 1), (2, 3)):
            with self.subTest(foe_at):
                self.assertEqual(self.state_after(foe_at=foe_at), 0x400)

    def test_no_second_action_otherwise(self):
        for case in ({"foe_at": (3, 3)}, {"foe_at": (4, 2)}, {"attractive": False},
                     {"skill": False}, {"action": 3}, {"hp": 0}, {"foe_hp": 0},
                     {"actor": 2}):
            with self.subTest(case):
                self.assertEqual(self.state_after(**case), WAITED)
        self.assertEqual(self.state_after(state=WAITED | 0x400), WAITED | 0x400,
                         "once a turn")
        self.assertEqual(self.state_after(index=0x41), WAITED, "not a player unit")

    def test_map_edge(self):
        self.assertEqual(self.state_after(holder_at=(0, 0), foe_at=(5, 5)), WAITED)


if __name__ == "__main__":
    unittest.main()
