"""ipatix sound mixer: what the built ROM copies to RAM, and where.

The audio itself is checked by ear or an emulator recording, not here.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402

BLOB = ROOT / "EngineHacks/QualityOfLife/SoundMixer/SoundMixer.dmp"
CPUSET_ARGS, SOUNDMAIN_POINTER = 0x080BE564, 0x080BD8D4
CODE_RAM, BUFFER_RAM = 0x03006500, 0x03006D60


class SoundMixerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hack = built_rom.load()  # FE7_Hack.gba

    def word(self, address):
        return struct.unpack_from("<I", self.hack, address - 0x08000000)[0]

    def test_the_whole_mixer_is_copied_to_its_ram(self):
        source, target, control = (self.word(CPUSET_ARGS + 4 * i) for i in range(3))
        blob = BLOB.read_bytes()
        start = (source & ~1) - 0x08000000
        self.assertEqual(self.hack[start:start + len(blob)], blob)
        self.assertEqual(target, CODE_RAM)
        self.assertEqual(control >> 24, 0x04)  # word copy
        self.assertEqual((control & 0x1FFFFF) * 4, len(blob))

    def test_soundmain_jumps_to_the_copy_in_thumb(self):
        self.assertEqual(self.word(SOUNDMAIN_POINTER), CODE_RAM | 1)

    def test_code_stops_before_the_work_buffer(self):
        blob = BLOB.read_bytes()
        self.assertLessEqual(CODE_RAM + len(blob), BUFFER_RAM)
        self.assertIn(struct.pack("<I", BUFFER_RAM), blob)


if __name__ == "__main__":
    unittest.main()
