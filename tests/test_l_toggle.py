"""Hold L as a battle starts to flip its animation.

Runs GetBattleAnimKind (0x802A430) in the built ROM.  Kinds: 0 and 3 are
animated, 1 is off.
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

ANIM_KIND, P_KEYS = 0x0802A430, 0x08B857F8
OPTION = 0x0202BBF8 + 0x42
ACTOR, TARGET = 0x0203A3F0, 0x0203A470
ON, OFF, SOLO, ON_MAP_BG = 0, 1, 2, 3
L, R = 0x200, 0x100
SOLO_OFF, SOLO_ON = 0, 0x4000  # unit state bits read by the vanilla helper


class LToggleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba

    def kind(self, setting, held=0, *, actor=(1, 0), target=(0x81, 0)):
        g = Gba(self.rom)
        keys = struct.unpack_from("<I", self.rom, P_KEYS - 0x08000000)[0]
        g.w16(keys + 4, held)
        g.w8(OPTION, setting << 1)
        for address, (index, state) in ((ACTOR, actor), (TARGET, target)):
            g.w8(address + 0xB, index)
            g.w32(address + 0xC, state)
        g.run(ANIM_KIND)
        return g.r0

    def test_without_l_the_option_is_unchanged(self):
        for setting in (ON, OFF, ON_MAP_BG):
            self.assertEqual(self.kind(setting), setting)
            self.assertEqual(self.kind(setting, R), setting)

    def test_l_flips_the_option(self):
        self.assertEqual(self.kind(ON, L), OFF)
        self.assertEqual(self.kind(ON_MAP_BG, L), OFF)
        self.assertEqual(self.kind(OFF, L), ON)

    def test_solo_uses_the_player_units_setting(self):
        animated = self.kind(SOLO, actor=(1, SOLO_ON))
        self.assertEqual(animated, ON)
        self.assertEqual(self.kind(SOLO, L, actor=(1, SOLO_ON)), OFF)
        # enemy attacks a player: the player's (target's) setting
        attacked = dict(actor=(0x81, 0), target=(1, SOLO_ON))
        self.assertEqual(self.kind(SOLO, **attacked), ON)
        self.assertEqual(self.kind(SOLO, L, **attacked), OFF)

    def test_solo_with_no_player_unit_is_off(self):
        sides = dict(actor=(0x81, SOLO_ON), target=(0x41, SOLO_ON))
        self.assertEqual(self.kind(SOLO, **sides), OFF)
        self.assertEqual(self.kind(SOLO, L, **sides), ON)


if __name__ == "__main__":
    unittest.main()
