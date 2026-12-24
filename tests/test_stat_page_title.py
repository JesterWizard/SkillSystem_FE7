"""The fourth stat page has no title art; it must reuse the third page's."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
SRC = ROOT / "EngineHacks/Necessary/ModularStatScreen/pages/ClampPageName.s"


class PageTitleTests(unittest.TestCase):
    def test_title_index_is_clamped_to_three_pages(self):
        try:
            from thumb_harness import AS, Harness, assemble, symbol_offsets
        except ImportError:
            raise unittest.SkipTest("unicorn not installed")
        if not AS.is_file():
            raise unittest.SkipTest("devkitARM not present")
        stop = symbol_offsets(SRC)["ClampPageName_Resume"]
        for page, shown in ((0, 0), (1, 1), (2, 2), (3, 2)):
            with self.subTest(page=page):
                out = Harness(assemble(SRC)).run(stop, regs={"r0": page})
                self.assertEqual(out["r5"], shown)

    def test_built_rom_hooks_the_title_drawer(self):
        hack = ROOT / "FE7_Hack.gba"
        if not hack.is_file():
            raise unittest.SkipTest("ROM not present")
        self.assertEqual(hack.read_bytes()[0x80A6C:0x80A70], b"\x00\x4b\x18\x47")


if __name__ == "__main__":
    unittest.main()
