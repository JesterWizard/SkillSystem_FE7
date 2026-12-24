"""Imbue restores HP equal to the unit's magic (unit+0x47, Str/Mag split)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
SRC = ROOT / "EngineHacks/SkillSystem/Skills/HPRestorationSkills/Imbue/Imbue.s"
UNIT = 0x02000000


class ImbueMagicTests(unittest.TestCase):
    def _percent(self, mag, strength, max_hp=20, present=True):
        try:
            import thumb_harness as th
        except ImportError:
            raise unittest.SkipTest("unicorn not installed")
        if not th.AS.exists():
            raise unittest.SkipTest("devkitARM not installed")
        src = SRC.read_text(encoding="utf-8")
        # swi 0x6 is the BIOS divide; the harness has no BIOS, so call a stub.
        src = src.replace("swi 0x6", "bl TestDiv") + (
            "\n.equ SkillTester, 0x08000000\n.equ ImbueIDLink, 0x02000100\n"
            "TestDiv:\n mov r2,#0\nTestDivLoop:\n cmp r0,r1\n blt TestDivDone\n"
            " sub r0,r0,r1\n add r2,#1\n b TestDivLoop\nTestDivDone:\n mov r0,r2\n bx lr\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "imbue.s"
            copy.write_text(src, encoding="utf-8")
            code = th.assemble(copy)
        h = th.Harness(code, skill_present=present)
        unit = bytearray(0x48)
        unit[0x12], unit[0x14], unit[0x47] = max_hp, strength, mag
        h.seed(UNIT, bytes(unit))
        h.seed(0x02000100, bytes(4))
        halt = len(code)
        regs = h.run(halt, regs={"r0": UNIT, "r1": 0, "lr": (th.CODE_BASE + halt) | 1})
        return regs["r0"]

    def test_percent_comes_from_magic_not_strength(self):
        # 5 Mag of 20 max HP: 500/20 rounded up as the routine does = 26%, heals 5.
        percent = self._percent(mag=5, strength=15)
        self.assertEqual(percent, 26)
        self.assertEqual(20 * percent // 100, 5)

    def test_no_magic_heals_nothing(self):
        self.assertEqual(20 * self._percent(mag=0, strength=15) // 100, 0)

    def test_without_the_skill_the_percent_is_unchanged(self):
        self.assertEqual(self._percent(mag=5, strength=5, present=False), 0)


if __name__ == "__main__":
    unittest.main()
