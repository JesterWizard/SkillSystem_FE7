"""Stat screen skill names: narrow font option, fit inside the panel, clean name redraw."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "EngineHacks" / "Necessary" / "ModularStatScreen" / "pages"
CONFIG = ROOT / "EngineHacks" / "Config.event"
HACK_ROM = ROOT / "FE7_Hack.gba"
MENU_GLYPHS = 0xB896B0
sys.path.insert(0, str(ROOT / "Tools"))

FLAG = 0x02000100  # stands in for the installer's MssNarrowSkillNames word


def run_get_skill_name(desc, narrow):
    """Run the page 3 name routine; return (buffer, returned r0, buffer address)."""
    try:
        import thumb_harness as th
    except ImportError:
        raise unittest.SkipTest("unicorn not installed")
    if not th.AS.exists():
        raise unittest.SkipTest("devkitARM not installed")
    src = (PAGES / "mss_page3_weapons_skills.s").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "page3.s"
        copy.write_text(f".equ MssNarrowSkillNames, {FLAG:#x}\n" + src, encoding="utf-8")
        code = th.assemble(copy, [PAGES])
        entry = th.symbol_offsets(copy, [PAGES])["GetSkillNameFromSkillDesc"]
    h = th.Harness(code)
    addr = 0x02000000
    h.seed(addr, desc)
    h.seed(FLAG, struct.pack("<I", narrow))
    halt = len(code)
    regs = h.run(halt, regs={"r0": addr, "lr": (th.CODE_BASE + halt) | 1}, entry_offset=entry)
    return h.read(addr, len(desc)), regs["r0"], addr


class NarrowSkillNameTests(unittest.TestCase):
    def test_option_is_on_by_default(self):
        self.assertRegex(CONFIG.read_text(encoding="utf-8"), r"(?m)^#define NARROW_SKILL_NAMES\b")

    def test_narrow_on_remaps_the_name(self):
        buf, r0, addr = run_get_skill_name(b"Ace: boosts\x00", 1)
        self.assertEqual(buf[:4], bytes([0x9B, 0x83, 0x85, 0x00]))
        self.assertEqual(r0, addr)

    def test_narrow_off_keeps_vanilla_letters(self):
        buf, r0, addr = run_get_skill_name(b"Ace: boosts\x00", 0)
        self.assertEqual(buf[:4], b"Ace\x00")
        self.assertEqual(r0, addr)


class SkillNameLayoutRomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not HACK_ROM.is_file():
            raise unittest.SkipTest("FE7_Hack.gba missing")
        cls.hack = HACK_ROM.read_bytes()

    def test_weapon_rank_bar_leaves_room_for_the_skill_column(self):
        # movs r0,#26 (bar width), then r0 = r1 * 26 for the fill.
        self.assertEqual(self.hack[0x803DE:0x803E0], struct.pack("<H", 0x201A))
        self.assertEqual(self.hack[0x803E4:0x803EA], struct.pack("<3H", 0x201A, 0x4348, 0x46C0))

    def test_identity_problems_fits_left_of_the_panel_border(self):
        def width(code):
            ptr = struct.unpack_from("<I", self.hack, MENU_GLYPHS + 4 * code)[0]
            return self.hack[(ptr & 0x1FFFFFF) + 5]

        narrow = dict(zip("abcdefgh", range(0x81, 0x89)))
        narrow.update({"n": 0x8B, "o": 0x8C, "r": 0x8F, "s": 0x90, "y": 0x99, "P": 0xA8, " ": 0xBC})
        total = sum(width(narrow.get(c, ord(c))) for c in "Identity Problems")
        self.assertLessEqual(21 * 8 + total, 232)


class LeftPanelNameSourceTests(unittest.TestCase):
    def test_name_tiles_are_cleared_before_redraw(self):
        src = (PAGES / "mss_leftstatscreen.s").read_text(encoding="utf-8")
        defs = (PAGES / "mss_defs.s").read_text(encoding="utf-8")
        macro = defs[defs.index(".macro draw_character_name_at"):]
        macro = macro[:macro.index(".endm")]
        self.assertIn("draw_character_name_at", src)
        self.assertLess(macro.index("Text_Clear"), macro.index("DrawTextInline"))


if __name__ == "__main__":
    unittest.main()
