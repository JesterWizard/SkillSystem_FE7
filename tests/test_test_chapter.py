"""USE_TEST_MAP installs the test chapter; without it the prologue is vanilla.

The define-on half assembles the whole buildfile with USE_TEST_MAP into a
temporary copy of FE7_clean.gba and reads the chapter back out of it.
"""
import os
import re
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "FE7_clean.gba"
BUILT = ROOT / "FE7_Hack.gba"
CHAPTER0 = 0xC9A200
ASSETS = 0xC9C9C8


def word(rom, off):
    return struct.unpack_from("<I", rom, off)[0]


def lz77(rom, off):
    size = word(rom, off) >> 8
    off += 4
    out = bytearray()
    while len(out) < size:
        flags = rom[off]
        off += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                a, b = rom[off], rom[off + 1]
                off += 2
                distance = ((a & 15) << 8 | b) + 1
                for _ in range((a >> 4) + 3):
                    out.append(out[-distance])
            else:
                out.append(rom[off])
                off += 1
    return bytes(out)


class DefaultOff(unittest.TestCase):
    def test_prologue_is_vanilla_by_default(self):
        if not (CLEAN.is_file() and BUILT.is_file()):
            raise unittest.SkipTest("ROMs not available")
        config = (ROOT / "EngineHacks/Config.event").read_text(errors="replace")
        if re.search(r"(?m)^\s*#define USE_TEST_MAP\b", config):
            raise unittest.SkipTest("USE_TEST_MAP is turned on")
        clean, hack = CLEAN.read_bytes(), BUILT.read_bytes()
        for start, size in ((CHAPTER0, 152), (ASSETS + 4 * 4, 4), (ASSETS + 4 * 6, 4)):
            self.assertEqual(hack[start:start + size], clean[start:start + size])


class Installed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        exe = ROOT / "EventAssembler" / ("ColorzCore.exe" if os.name == "nt" else "ColorzCore")
        if not (CLEAN.is_file() and BUILT.is_file() and exe.is_file()):
            raise unittest.SkipTest("ROMs or ColorzCore not available")
        config = (ROOT / "EngineHacks/Config.event").read_text(errors="replace")
        on = re.search(r"(?m)^\s*#define USE_TEST_MAP\b", config)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "chapter.gba"
            shutil.copyfile(CLEAN, out)
            wrapper = ROOT / "_test_chapter_build.event"
            define = "" if on else "#define USE_TEST_MAP\n"
            wrapper.write_text(define + '#include "ROMBuildfile.event"\n')
            try:
                run = subprocess.run(
                    [str(exe), "A", "FE7", f"-output:{out}", f"-input:{wrapper}"],
                    cwd=ROOT / "EventAssembler", capture_output=True, text=True,
                )
            finally:
                wrapper.unlink()
            if "No errors" not in run.stdout + run.stderr:
                raise AssertionError((run.stdout + run.stderr)[-2000:])
            cls.hack = out.read_bytes()

    def asset(self, index):
        return word(self.hack, ASSETS + 4 * index) - 0x08000000

    def test_map_matches_the_tmx(self):
        tmx = (ROOT / "Maps/TestChapter.tmx").read_text()
        csv = tmx.split('encoding="csv">')[1].split("</data>")[0]
        tiles = [(int(v) - 1) * 4 for v in csv.replace("\n", "").split(",")]
        data = lz77(self.hack, self.asset(self.hack[CHAPTER0 + 8]))
        self.assertEqual((data[0], data[1]), (15, 10))
        self.assertEqual(list(struct.unpack_from("<150H", data, 2)), tiles)

    def test_events_load_allies_and_enemies(self):
        table = self.asset(self.hack[CHAPTER0 + 0x78])
        enemies = word(self.hack, table + 4 * 6) - 0x08000000
        allies = word(self.hack, table + 4 * 10) - 0x08000000
        self.assertEqual(list(self.hack[allies:allies + 2]), [0x03, 0x02])
        self.assertEqual(list(self.hack[allies + 16:allies + 18]), [0x30, 0x28])
        self.assertEqual(list(self.hack[enemies:enemies + 2]), [0x87, 0x39])

    def test_title_and_objective_text_are_replaced(self):
        clean = CLEAN.read_bytes()
        for off in (0x70, 0x72, 0x8C, 0x8E):
            at = CHAPTER0 + off
            self.assertNotEqual(self.hack[at:at + 2], clean[at:at + 2], hex(off))


if __name__ == "__main__":
    unittest.main()
