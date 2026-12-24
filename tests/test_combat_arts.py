"""Combat Arts: a menu command that makes one skill proc and costs durability.

Runs the built ROM's routines under Unicorn. Skill lookup, weapon-rank and
attack-usability checks are stubbed.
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

MARKER = 0x0203F101
ACTOR, TARGET = 0x0203A3F0, 0x0203A470
ACTIVE_UNIT = 0x03004690
UNIT = EWRAM + 0x1000
HIT, DATA = EWRAM + 0x2000, EWRAM + 0x2100
D100, ATTACK_EFFECT = 0x0802857C, 0x08021A3C
CAN_USE, ATTACK_USABILITY = 0x080161A4, 0x0802357C
ADEPT, AETHER, ASTRA, LUNA = 6, 7, 8, 12


class CombatArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()
        if "CombatArtRoll" not in cls.syms:
            raise AssertionError("Combat Arts are not in the built ROM")

    def machine(self, marker=0):
        g = Gba(self.rom)
        g.w8(MARKER, marker)
        self.rolls = []
        return g

    def fake(self, g, address, result):
        """Replace a routine reached by any kind of branch."""
        from unicorn import UC_HOOK_CODE
        from unicorn import arm_const as arm

        def hook(uc, at, size, _):
            if at == address:
                self.rolls.append(address)
                uc.reg_write(arm.UC_ARM_REG_R0, result)
                uc.reg_write(arm.UC_ARM_REG_PC, uc.reg_read(arm.UC_ARM_REG_LR))

        g.uc.hook_add(UC_HOOK_CODE, hook)

    def call(self, g, name, *args):
        g.set_args(*args)
        g.run(self.syms[name])
        return g.r0

    # -- the roll --------------------------------------------------------
    def roll(self, marker, art, unit=ACTOR):
        g = self.machine(marker)
        g.stub(D100, lambda gba: gba.set_args(0x55))  # "the dice were rolled"
        return self.call(g, "CombatArtRoll", 30, unit, art)

    def test_chosen_art_always_procs(self):
        self.assertEqual(self.roll(LUNA, LUNA), 1)

    def test_other_art_skills_do_not_roll(self):
        self.assertEqual(self.roll(LUNA, AETHER), 0)

    def test_normal_attacks_and_other_commands_roll(self):
        for marker in (0, 3, 4, 5, 17):
            self.assertEqual(self.roll(marker, LUNA), 0x55, marker)

    def test_the_opponent_still_rolls(self):
        self.assertEqual(self.roll(LUNA, LUNA, unit=TARGET), 0x55)

    def luna(self, marker):
        g = self.machine(marker)
        g.stub(self.syms["SkillTester"], lambda gba: gba.set_args(1))
        g.stub(D100, lambda gba: gba.set_args(0))  # the dice always fail
        g.w16(DATA + 4, 4)     # damage
        g.w16(DATA + 6, 11)    # attack before defence
        self.call(g, "Proc_Luna", ACTOR, TARGET, HIT, DATA)
        return g.r16(DATA + 4)

    def test_installed_luna_proc_obeys_the_art(self):
        self.assertEqual(self.luna(LUNA), 11)
        self.assertEqual(self.luna(0), 4)

    # -- durability ------------------------------------------------------
    def cost(self, marker, uses, unit=ACTOR, attributes=0):
        g = self.machine(marker)
        g.w16(unit + 0x48, uses << 8 | 1)
        g.w32(unit + 0x4C, attributes)
        self.call(g, "Proc_CombatArtCost", unit, TARGET)
        self.assertEqual(g.r8(unit + 0x48), 1)
        return g.r8(unit + 0x49)

    def test_each_art_strike_costs_extra_uses(self):
        self.assertEqual(self.cost(AETHER, 40), 37)
        self.assertEqual(self.cost(LUNA, 40), 38)
        self.assertEqual(self.cost(ASTRA, 40), 40)

    def test_cost_leaves_the_last_use_for_the_strike(self):
        self.assertEqual(self.cost(AETHER, 4), 1)
        self.assertEqual(self.cost(AETHER, 2), 1)

    def test_no_cost_without_an_art(self):
        self.assertEqual(self.cost(0, 40), 40)
        self.assertEqual(self.cost(5, 40), 40)
        self.assertEqual(self.cost(LUNA, 40, unit=TARGET), 40)
        self.assertEqual(self.cost(LUNA, 40, attributes=8), 40)

    def test_arts_strike_once(self):
        for marker, expected in ((LUNA, 0), (0, 2), (5, 2)):
            g = self.machine(marker)
            self.assertEqual(
                self.call(g, "CombatArtsRestrictDoubling", ACTOR, TARGET, 1), expected)

    # -- the menu --------------------------------------------------------
    def usable(self, uses=46, has_skill=True, state=0, can_use=1, target=1):
        g = self.machine()
        g.stub(self.syms["SkillTester"], lambda gba: gba.set_args(int(has_skill)))
        g.stub(CAN_USE, lambda gba: gba.set_args(can_use))
        g.stub(ATTACK_USABILITY, lambda gba: gba.set_args(target))
        g.w32(ACTIVE_UNIT, UNIT)
        g.w32(UNIT + 0x0C, state)
        g.w16(UNIT + 0x1E, 3 << 8 | 0x6B)
        g.w16(UNIT + 0x20, uses << 8 | 1)
        return self.call(g, "AetherUsability", 0, 0)

    def test_art_is_listed_when_it_can_be_paid_for(self):
        self.assertEqual(self.usable(), 1)
        self.assertEqual(self.usable(uses=4), 1)

    def test_art_is_hidden_otherwise(self):
        for case in (dict(has_skill=False), dict(uses=3), dict(state=0x40),
                     dict(can_use=0), dict(target=3)):
            self.assertEqual(self.usable(**case), 3, case)

    def test_choosing_an_art_marks_the_attack(self):
        g = self.machine()
        self.fake(g, ATTACK_EFFECT, 0x17)
        self.assertEqual(self.call(g, "LunaEffect", 0, 0), 0x17)
        self.assertEqual(g.r8(MARKER), LUNA)

    def test_opening_the_menu_drops_an_abandoned_art(self):
        g = self.machine(LUNA)
        g.stub(self.syms["SkillTester"], lambda gba: gba.set_args(0))
        g.w32(ACTIVE_UNIT, UNIT)
        self.call(g, "SkillsUsability", 0, 0)
        self.assertEqual(g.r8(MARKER), 0)

    def test_battle_spends_the_marker(self):
        g = self.machine(LUNA)
        self.call(g, "ClearAttackMarker")
        self.assertEqual(g.r8(MARKER), 0)

    # -- wiring ----------------------------------------------------------
    def pointed_to_from_a_list(self, name):
        return struct.pack("<I", self.syms[name]) in self.rom or \
            struct.pack("<I", self.syms[name] | 1) in self.rom

    def test_routines_are_installed(self):
        for name in ("Proc_CombatArtCost", "CombatArtsRestrictDoubling",
                     "ClearAttackMarker", "AdeptUsability", "SureShotEffect"):
            self.assertTrue(self.pointed_to_from_a_list(name), name)


if __name__ == "__main__":
    unittest.main()
