"""Modular pre-battle skills: table rows that adjust battle stats.

Runs the built ROM's routine under Unicorn with rows written over its (empty)
table. Skill lookup is stubbed.
"""
import sys
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import EWRAM, UNICORN_ERROR, Gba  # noqa: E402

MARKER, ACTOR, TARGET = 0x0203F101, 0x0203A3F0, 0x0203A470
ATK, DEF, SPD, HIT, CRIT = 0x5A, 0x5C, 0x5E, 0x60, 0x66
ADD, SUB, FRACTION, SHIFT = 1, 2, 3, 4
SKILL, LUNA = 40, 12


def row(skill, art, *triples):
    body = bytes([0, skill, art, 0]) + bytes(b for t in triples for b in t)
    return body.ljust(64, b"\0")


class ModularPreBattleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()
        if "ModularPreBattleSkill" not in cls.syms:
            raise AssertionError("modular pre-battle skills are not in the ROM")
        cls.table = built_rom.offset(cls.rom, cls.syms["ModularPreBattleTable"])

    def run_rows(self, *rows, unit=ACTOR, marker=0, owned=(SKILL,), **stats):
        from unicorn.arm_const import UC_ARM_REG_R1

        rom = bytearray(self.rom)
        data = b"".join(rows) + bytes(64)
        rom[self.table:self.table + len(data)] = data
        g = Gba(bytes(rom))
        g.stub(self.syms["SkillTester"],
               lambda gba: gba.set_args(int(gba.uc.reg_read(UC_ARM_REG_R1) in owned)))
        g.w8(MARKER, marker)
        offsets = {"atk": ATK, "defense": DEF, "spd": SPD, "hit": HIT, "crit": CRIT}
        for name, value in stats.items():
            g.w16(unit + offsets[name], value)
        g.set_args(unit, TARGET if unit == ACTOR else ACTOR)
        g.run(self.syms["ModularPreBattleSkill"])
        return {name: g.r16(unit + offsets[name]) for name in stats}

    def test_the_shipped_table_is_empty(self):
        self.assertEqual(self.rom[self.table:self.table + 64], bytes(64))

    def test_operations(self):
        for op, value, expected in ((ADD, 5, 25), (SUB, 5, 15), (FRACTION, 0x32, 30),
                                    (SHIFT, 0x21, 40), (FRACTION, 0x30, 20)):
            out = self.run_rows(row(SKILL, 0, (ATK, op, value)), atk=20)
            self.assertEqual(out["atk"], expected, (op, value))

    def test_several_stats_and_rows(self):
        out = self.run_rows(
            row(SKILL, 0, (ATK, ADD, 3), (DEF, ADD, 4), (SPD, SUB, 1)),
            row(SKILL, 0, (ATK, ADD, 2)), atk=10, defense=5, spd=8)
        self.assertEqual(out, {"atk": 15, "defense": 9, "spd": 7})

    def test_caps(self):
        rows = row(SKILL, 0, (ATK, ADD, 200), (HIT, ADD, 200), (CRIT, SUB, 50))
        self.assertEqual(self.run_rows(rows, atk=20, hit=100, crit=10),
                         {"atk": 127, "hit": 255, "crit": 0})

    def test_without_the_skill_nothing_changes(self):
        out = self.run_rows(row(SKILL, 0, (ATK, ADD, 5)), owned=(), atk=20)
        self.assertEqual(out["atk"], 20)

    def test_a_disabled_row_is_skipped_not_the_end(self):
        out = self.run_rows(row(0xFF, 0, (ATK, ADD, 50)), row(SKILL, 0, (ATK, ADD, 5)),
                            owned=(SKILL, 0xFF), atk=20)
        self.assertEqual(out["atk"], 25)

    def test_art_row_needs_that_art_and_the_attacker(self):
        rows = row(SKILL, LUNA, (ATK, ADD, 5))
        self.assertEqual(self.run_rows(rows, marker=LUNA, atk=20)["atk"], 25)
        self.assertEqual(self.run_rows(rows, marker=0, atk=20)["atk"], 20)
        self.assertEqual(self.run_rows(rows, marker=7, atk=20)["atk"], 20)
        self.assertEqual(self.run_rows(rows, marker=LUNA, unit=TARGET, atk=20)["atk"], 20)

    def test_it_is_in_the_post_stats_list(self):
        word = struct.pack("<I", self.syms["ModularPreBattleSkill"] | 1)
        plain = struct.pack("<I", self.syms["ModularPreBattleSkill"])
        self.assertTrue(word in self.rom or plain in self.rom)


if __name__ == "__main__":
    unittest.main()
