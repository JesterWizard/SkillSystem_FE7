"""A unit with every skill slot full forgets one to learn a scroll's skill.

Runs the built ROM's routines under Unicorn. Skill lookup, the menu engine,
the popup and drawing are stubbed, so this proves the choice logic and the
wiring, not what the menu looks like.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import (EWRAM, IWRAM, RETURN_MAGIC,  # noqa: E402
                               UNICORN_ERROR, Gba)

LYN = 0x0202BD50            # GetUnit(1)
ACTION = 0x0203A85C
PROC_START_BLOCKING = 0x080044F8
CREATE_POPUP = 0x0800AD40
SET_POPUP_UNIT, SET_POPUP_SHORT = 0x0800AD1C, 0x0800AD28
LOAD_UI, LOAD_ICON_PALETTES, START_MENU = 0x0804A210, 0x08004D2C, 0x0804A254
PROC = EWRAM + 0x20000
MENU, ITEM = EWRAM + 0x21000, EWRAM + 0x22000
SP = IWRAM + 0x7E00
SKILLS = [11, 12, 13, 14, 15, 16, 17]
NEW = 26
SCROLL = NEW << 8 | 0x9F
VULNERARY = 3 << 8 | 0x6B


class ForgetSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()

    def machine(self, skills=SKILLS, faction=0):
        g = Gba(self.rom)
        g.w8(LYN + 0x0B, faction | 1)
        for i, skill in enumerate(skills):
            g.w8(LYN + 0x32 + i, skill)
        g.w16(LYN + 0x1E, SCROLL)
        g.w16(LYN + 0x20, VULNERARY)
        g.w8(ACTION + 0x0C, 1)
        g.w8(ACTION + 0x12, 0)
        self.calls = []

        def record(address, name):
            g.stub(address, lambda gba: self.calls.append((name, gba.r0, gba.r1)))

        record(PROC_START_BLOCKING, "proc")
        record(CREATE_POPUP, "popup")
        record(SET_POPUP_UNIT, "popup_unit")
        record(SET_POPUP_SHORT, "popup_skill")
        record(LOAD_UI, "load_ui")
        record(LOAD_ICON_PALETTES, "palettes")
        record(START_MENU, "menu")
        known = set(skills)
        g.stub(self.syms["SkillTester"], lambda gba: gba.set_args(int(gba.r1 in known)))
        g.stub(self.syms["SkillAdder"], lambda gba: self.calls.append(("add", gba.r0, gba.r1)))
        return g

    def call(self, g, name, *args):
        g.set_args(*args)
        g.run(self.syms[name])
        return g.r0

    def skills(self, g):
        return [g.r8(LYN + 0x32 + i) for i in range(7)]

    def items(self, g):
        return [g.r16(LYN + 0x1E), g.r16(LYN + 0x20)]

    def names(self):
        return [c[0] for c in self.calls]

    # -- the scroll can be used -----------------------------------------
    def use_check(self, name, unit_in_r4, skills):
        from unicorn import arm_const as arm

        g = self.machine(skills)
        g.w32(SP, 0)
        g.w32(SP + 4, 0)
        g.w32(SP + 8, RETURN_MAGIC | 1)
        for reg, value in unit_in_r4.items():
            g.uc.reg_write(getattr(arm, f"UC_ARM_REG_{reg}"), value)
        g.run(self.syms[name], sp=SP)
        return g.r0

    def test_full_unit_can_use_a_new_skill(self):
        self.assertEqual(self.use_check("MultiScrollTargeting", {"R4": LYN, "R5": SCROLL}, SKILLS), 1)

    def test_known_skill_still_refused(self):
        known = SKILLS[:6] + [NEW]
        self.assertEqual(self.use_check("MultiScrollTargeting", {"R4": LYN, "R5": SCROLL}, known), 0)

    # -- using it -------------------------------------------------------
    def use(self, skills):
        from unicorn import UC_HOOK_CODE
        from unicorn import arm_const as arm

        g = self.machine(skills)
        g.stub(self.syms["LearnScrollSkill"], lambda gba: self.calls.append(("learn", gba.r0, gba.r1)))
        g.uc.reg_write(arm.UC_ARM_REG_R4, 0)
        g.uc.reg_write(arm.UC_ARM_REG_R5, PROC)
        g.uc.reg_write(arm.UC_ARM_REG_SP, SP)
        done = []

        def stop(uc, address, size, _):
            if address == 0x0802D234:  # DoItemAction common end
                done.append(address)
                uc.emu_stop()

        g.uc.hook_add(UC_HOOK_CODE, stop)
        g.uc.emu_start(self.syms["MultiScrollEffect"] | 1, 0, count=20000)
        self.assertTrue(done)
        self.assertEqual(g.uc.reg_read(arm.UC_ARM_REG_SP), SP)
        return g

    def test_full_unit_is_asked_and_keeps_the_scroll(self):
        g = self.use(SKILLS)
        self.assertEqual(self.calls, [("proc", self.syms["ForgetSkillProc"], PROC)])
        self.assertEqual(self.items(g), [SCROLL, VULNERARY])

    def test_unit_with_room_learns_at_once(self):
        g = self.use(SKILLS[:6])
        self.assertEqual(self.names(), ["learn"])
        self.assertEqual(self.items(g), [VULNERARY, 0])

    # -- the menu -------------------------------------------------------
    def test_proc_opens_the_menu_then_applies_the_choice(self):
        proc = self.syms["ForgetSkillProc"] & built_rom.ROM_ADDR_MASK
        words = struct.unpack_from("<6I", self.rom, proc)
        self.assertEqual(words[:4], (
            0x16, self.syms["OpenForgetMenu"] | 1,
            0x16, self.syms["FinishForgetSkill"] | 1))
        g = self.machine()
        self.assertEqual(self.call(g, "OpenForgetMenu", PROC), 0)
        self.assertIn(("menu", self.syms["ForgetSkillMenuDef"], PROC), self.calls)

    def test_menu_has_eight_rows_and_no_b_exit(self):
        base = self.syms["ForgetSkillMenuDef"] & built_rom.ROM_ADDR_MASK
        definition = struct.unpack_from("<9I", self.rom, base)
        self.assertEqual(definition[6], 0)
        items = definition[2] & built_rom.ROM_ADDR_MASK
        for row in range(8):
            fields = struct.unpack_from("<9I", self.rom, items + 36 * row)
            self.assertEqual(fields[3:6], tuple(
                self.syms[n] | 1 for n in
                ("ForgetSkillUsability", "ForgetSkillDraw", "ForgetSkillSelect")))
        self.assertEqual(struct.unpack_from("<9I", self.rom, items + 36 * 8), (0,) * 9)

    def test_players_see_seven_skills_and_the_new_one(self):
        g = self.machine()
        shown = [self.call(g, "ForgetSkillUsability", 0, row) for row in range(8)]
        self.assertEqual(shown, [1] * 8)

    def test_other_factions_see_one_row_fewer(self):
        g = self.machine(faction=0x40)
        shown = [self.call(g, "ForgetSkillUsability", 0, row) for row in range(8)]
        self.assertEqual(shown, [1] * 7 + [3])

    def test_selecting_a_row_records_it_and_closes(self):
        g = self.machine()
        g.w32(MENU + 0x14, PROC)
        g.w8(ITEM + 0x3C, 5)
        self.assertEqual(self.call(g, "ForgetSkillSelect", MENU, ITEM), 0x17)
        self.assertEqual(g.r32(PROC + 0x2C), 5)

    # -- the choice -----------------------------------------------------
    def finish(self, row):
        g = self.machine()
        g.w32(PROC + 0x2C, row)
        return g, self.call(g, "FinishForgetSkill", PROC)

    def test_forgetting_a_skill_learns_the_new_one(self):
        for row in (0, 3, 6):
            g, result = self.finish(row)
            expected = list(SKILLS)
            expected[row] = NEW
            self.assertEqual(self.skills(g), expected)
            self.assertEqual(self.items(g), [VULNERARY, 0])
            self.assertIn(("popup_skill", NEW), [c[:2] for c in self.calls])
            self.assertIn("popup", self.names())
            self.assertEqual(result, 0)  # waits for the popup

    def test_picking_the_new_skill_changes_nothing(self):
        g, result = self.finish(7)
        self.assertEqual(self.skills(g), SKILLS)
        self.assertEqual(self.items(g), [SCROLL, VULNERARY])
        self.assertEqual(self.calls, [])
        self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main()
