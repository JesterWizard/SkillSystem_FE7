"""Battle themes by character and chapter.

Runs FE7's battle music chooser (0x8067E48) in the built ROM and catches the
song it asks for.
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

LOOKUP, CHOOSE, PLAY = 0x08068110, 0x08067E48, 0x0806768C
VANILLA = 0x08BDAF80
LEFT_PTR, RIGHT_PTR, CHAPTER = 0x0203E094, 0x0203E098, 0x0202BBF8 + 0x0E
LEFT, RIGHT = 0x0203A3F0, 0x0203A470
PLAYER, ENEMY = 0x01, 0x81
ANY = 0xFF


class BattleThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.hack = built_rom.load()  # FE7_Hack.gba
        word = lambda a: struct.unpack_from("<I", cls.hack, a - 0x08000000)[0]
        cls.boss, cls.boss_song = word(VANILLA), word(VANILLA + 4)

    def machine(self, left, right, rows=(), chapter=1):
        # point the lookup's table literal at a table of our own in RAM
        table = 0x02030000
        code = struct.unpack_from("<I", self.hack, LOOKUP - 0x08000000 + 4)[0] & ~1
        chapter_word = self.hack.index(struct.pack("<I", CHAPTER), code - 0x08000000)
        rom = bytearray(self.hack)
        struct.pack_into("<I", rom, chapter_word + 4, table)
        g = Gba(bytes(rom))
        data = b"".join(struct.pack("<BBH", *row) for row in rows) + bytes(4)
        for i, byte in enumerate(data):
            g.w8(table + i, byte)
        g.w8(CHAPTER, chapter)
        for pointer, unit, (character, faction) in (
                (LEFT_PTR, LEFT, left), (RIGHT_PTR, RIGHT, right)):
            record = 0x02031000 + 0x100 * (unit == RIGHT)
            g.w32(pointer, unit)
            g.w32(unit, record)
            g.w32(unit + 4, record + 0x40)
            g.w8(record + 4, character)
            g.w8(unit + 0xB, faction)
        return g

    def song(self, left, right, rows=(), chapter=1):
        g = self.machine(left, right, rows, chapter)
        g.set_args(LEFT)
        g.run(LOOKUP)
        return g.r0 - (1 << 32) if g.r0 >> 31 else g.r0

    def test_without_rows_vanilla_is_unchanged(self):
        hero, boss = (1, PLAYER), (self.boss, ENEMY)
        self.assertEqual(self.song(boss, hero), self.boss_song)
        self.assertEqual(self.song((0xF0, ENEMY), hero), -1)
        self.assertEqual(self.song((self.boss, PLAYER), hero), -1)

    def test_a_row_applies_to_either_side_and_any_faction(self):
        rows = [(1, ANY, 0x20)]
        self.assertEqual(self.song((1, PLAYER), (0xF0, ENEMY), rows), 0x20)
        self.assertEqual(self.song((0xF0, ENEMY), (1, PLAYER), rows), 0x20)
        self.assertEqual(self.song((2, PLAYER), (0xF0, ENEMY), rows), -1)

    def test_chapter_rows(self):
        rows = [(1, 5, 0x21), (1, ANY, 0x20)]
        hero, foe = (1, PLAYER), (0xF0, ENEMY)
        self.assertEqual(self.song(hero, foe, rows, chapter=5), 0x21)
        self.assertEqual(self.song(hero, foe, rows, chapter=6), 0x20)
        self.assertEqual(self.song(hero, foe, rows[:1], chapter=6), -1)

    def test_a_player_units_theme_reaches_the_music_call(self):
        from unicorn import UC_HOOK_CODE
        from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
        g = self.machine((1, PLAYER), (0xF0, ENEMY), [(1, ANY, 0x20)])
        played = []

        def catch(uc, address, size, user):
            played.append(uc.reg_read(UC_ARM_REG_R0))
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

        g.uc.hook_add(UC_HOOK_CODE, catch, begin=PLAY, end=PLAY)
        g.w16(0x0203E010, 1)  # the left side is present
        for unit in (LEFT, RIGHT):
            g.w32(unit + 4, 0x02031040)
        g.run(CHOOSE)
        self.assertEqual(played, [0x20])


if __name__ == "__main__":
    unittest.main()
