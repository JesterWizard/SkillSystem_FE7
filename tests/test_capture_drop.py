"""Capture: the dropped captive's EXP, and no death quote for a captured enemy.

Runs the built ROM. Drawing routines, the proc system and the vanilla drop
refresh are stubbed; unit lookup, flags, quote tables, EXP and level up are the
game's own code.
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

DEATH_QUOTE, RESUME = 0x08079624, 0x0807962C
CHECK_FLAG = 0x080798F8
DROP_PROC_REF, DROP_PROC_VANILLA = 0x0802F414, 0x08B96310
AFTER_DROP, NEW_BLOCKING = 0x0802F38C, 0x080044F8
CLEAR_MOVE_UNITS, ADD_ANIM_ACTOR, REFRESH = 0x0806CCB8, 0x0806EB44, 0x08025724
UNIT_TABLE_PLAYER, UNIT_TABLE_RED = 0x0202BD50, 0x0202CEC0
ACTIVE_UNIT, ACTION = 0x03004690, 0x0203A85C
BATTLE_ACTOR, TARGET, MAP_ANIM = 0x0203A3F0, 0x0203A470, 0x0203E0FC
CHAPTER = 0x0202BBF8
# Lyn and her Lord class.
LYN, LORD = 0x08BDCE4C, 0x08BE015C + 0x54 * 2
CAPTURING = 1 << 30


class CaptureDropTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()

    def word(self, address):
        return struct.unpack_from("<I", self.rom, address - 0x08000000)[0]

    # -- death quote -----------------------------------------------------
    def quoted_boss(self):
        """(character id, flag) of the first boss with a flagged quote."""
        row = self.word(0x08079678)
        while self.rom[row - 0x08000000]:
            flag = self.word(row + 8)
            if flag:
                return self.rom[row - 0x08000000], flag
            row += 12
        self.fail("no flagged quote")

    def quote(self, *, player=True, capturing=True, red=True, hp=0, same=True):
        char, flag = self.quoted_boss()
        g = Gba(self.rom)
        g.w32(ACTIVE_UNIT, UNIT_TABLE_PLAYER)
        g.w8(UNIT_TABLE_PLAYER + 0xB, 1 if player else 0x81)
        g.w32(UNIT_TABLE_PLAYER + 0xC, CAPTURING if capturing else 0)
        g.w32(TARGET, UNIT_TABLE_RED)          # stands in for character data
        g.w8(UNIT_TABLE_RED + 4, char if same else char + 1)
        g.w8(TARGET + 0xB, 0x81 if red else 1)
        g.w8(TARGET + 0x13, hp)
        reached = []

        def resume(uc, address, size, _):
            reached.append(address)
            uc.emu_stop()

        from unicorn import UC_HOOK_CODE
        g.uc.hook_add(UC_HOOK_CODE, resume, begin=RESUME, end=RESUME)
        g.set_args(char)
        g.run(DEATH_QUOTE)
        if reached:
            return "vanilla", None
        g.set_args(flag)
        g.run(CHECK_FLAG)
        return "skipped", g.r0 & 0xFF

    def test_captured_boss_has_no_quote_but_sets_its_flag(self):
        self.assertEqual(self.quote(), ("skipped", 1))

    def test_quote_is_vanilla_unless_the_enemy_was_captured(self):
        for case in ({"player": False}, {"capturing": False}, {"red": False},
                     {"hp": 1}, {"same": False}):
            with self.subTest(case):
                self.assertEqual(self.quote(**case)[0], "vanilla")

    # -- drop EXP --------------------------------------------------------
    def machine(self, *, exp=73, carrier=1, dead=True, dropped=0x81):
        g = Gba(self.rom)
        for base, ident, char, job in ((UNIT_TABLE_PLAYER, 1, LYN, LORD),
                                       (UNIT_TABLE_RED, 0x81, LYN, LORD)):
            g.w32(base, char)
            g.w32(base + 4, job)
            for offset, value in ((8, 1), (9, exp), (0xB, ident), (0x12, 16),
                                  (0x13, 16), (0x14, 4), (0x15, 7), (0x16, 9)):
                g.w8(base + offset, value)
        if dead:
            g.w32(UNIT_TABLE_RED, 0)
        g.w8(ACTION + 0xC, carrier)
        g.w8(ACTION + 0xD, dropped)
        return g

    def blocks(self, **kwargs):
        g = self.machine(**kwargs)
        started, dropped = [], []
        g.stub(AFTER_DROP, lambda gba: dropped.append(1))
        g.stub(NEW_BLOCKING, lambda gba: started.append(gba.r0))
        g.set_args(0x02030000)
        g.run(self.syms["GiveDropExp"])
        self.assertEqual(dropped, [1], "the displaced call still runs")
        return started

    def test_dropping_a_captive_starts_the_exp_proc(self):
        self.assertEqual(len(self.blocks()), 1)

    def test_no_exp_for_other_drops(self):
        self.assertEqual(self.blocks(dead=False), [], "an ally set down")
        self.assertEqual(self.blocks(carrier=0x81), [], "an enemy dropping")
        self.assertEqual(self.blocks(dropped=1), [], "a player unit")

    def give(self, **kwargs):
        g = self.machine(**kwargs)
        for address in (CLEAR_MOVE_UNITS, ADD_ANIM_ACTOR, REFRESH):
            g.stub(address, lambda gba: None)
        g.run(self.syms["GiveDropExpStart"])
        shown = (g.r8(BATTLE_ACTOR + 0x6E), g.r8(MAP_ANIM + 0x5E))
        before = g.r8(UNIT_TABLE_PLAYER + 9)
        g.run(self.syms["GiveDropExpEnd"])
        unit = [g.r8(UNIT_TABLE_PLAYER + n) for n in (8, 9)]
        return shown, before, unit

    def test_ten_exp_is_shown_then_saved(self):
        self.assertEqual(self.give(exp=73), ((10, 1), 73, [1, 83]))

    def test_level_up(self):
        self.assertEqual(self.give(exp=95)[2], [2, 5])
        self.assertEqual(self.give(exp=89)[2], [1, 99])
        self.assertEqual(self.give(exp=90)[2], [2, 0])

    # -- wiring ----------------------------------------------------------
    def test_drop_action_waits_before_ending(self):
        script = self.word(DROP_PROC_REF)
        self.assertNotEqual(script, DROP_PROC_VANILLA)
        ops = [(self.word(script + 8 * i), self.word(script + 8 * i + 4)) for i in range(6)]
        vanilla = [(self.word(DROP_PROC_VANILLA + 8 * i),
                    self.word(DROP_PROC_VANILLA + 8 * i + 4)) for i in range(3)]
        self.assertEqual(ops[:3], vanilla)
        self.assertEqual(ops[3], (2, self.syms["GiveDropExp"] | 1))
        self.assertEqual(ops[4], (0x0001000E, 0), "sleep, so the EXP proc is not ended")
        self.assertEqual(ops[5], (0, 0))

    def test_exp_script_does_not_release_a_game_lock(self):
        start = self.syms["GiveDropExpStart"] | 1
        offset = self.rom.find(struct.pack("<II", 2, start))
        calls = []
        while True:
            op, pointer = struct.unpack_from("<II", self.rom, offset)
            if op == 0:
                break
            calls.append(pointer)
            offset += 8
        self.assertIn(0x0806E7C5, calls)
        self.assertNotIn(0x08015319, calls)


if __name__ == "__main__":
    unittest.main()
