"""Execute Lull.s on a Thumb CPU and check it cancels the opponent's rallies.

Lull.s is assembled and linked against small stand-ins for the two rally-flag
getters, so it reads rallies the way the FE7 build stores them (BWL bytes, not
the FE8 debuff entry). SkillTester is intercepted. This proves the arithmetic
and branches, not that lyn placed the routine in the ROM.
"""
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SKILLS = ROOT / "EngineHacks/SkillSystem/Skills/StatModifierSkills"
SRC = SKILLS / "LullSkills/Lull.s"
DEBUFFS = ROOT / "EngineHacks/Necessary/Debuffs/Debuffs.event"
LOOP = ROOT / "EngineHacks/Necessary/CalcLoops/PreBattleCalcLoop/PreBattleCalcLoop.event"

CODE_BASE = 0x08000000
SKILLTESTER = 0x09000001
ATTACKER = 0x02000000
DEFENDER = 0x02000100
FLAGS = 0x1E  # stand-in: rally byte in the synthetic unit
MAG_FLAG = 0x1F

STR, SKL, SPD, DEF, RES, LUK, MOV, SPEC = (1 << i for i in range(8))
IDS = {"Str": 1, "Skl": 2, "Spd": 3, "Def": 4, "Res": 5, "Lck": 6, "Spectrum": 7, "Mag": 8}
# battle-struct halfwords
BASE = {"atk": (0x5A, 30), "def": (0x5C, 20), "as": (0x5E, 15), "hit": (0x60, 100),
        "avo": (0x62, 40), "crit": (0x66, 10), "cavo": (0x68, 12)}
PHYSICAL, MAGIC, MAGIC_SWORD = 0x01, 0x02, 0x41


def _tool(name):
    win = Path(r"C:\devkitPro\devkitARM\bin") / f"arm-none-eabi-{name}.exe"
    return str(win) if win.exists() else shutil.which(f"arm-none-eabi-{name}")


def _amounts():
    text = DEBUFFS.read_text(encoding="utf-8")
    return dict(re.findall(r"^(\w+RallyAmount_Link):\s*\nWORD\s+(\d+)", text, re.M))


def _wrapper():
    lines = ['.include "%s"' % SRC.as_posix(), ".thumb", ".align 2"]
    lines += [
        "GetUnitBwlRallyFlags:", f"  ldrb r0, [r0, #{FLAGS}]", "  bx lr",
        "GetUnitRallyMagFlag:", f"  ldrb r0, [r0, #{MAG_FLAG}]", "  bx lr",
        "StopHere:", "  nop", "  nop", ".align 2",
    ]
    for label, value in _amounts().items():
        lines += [f"{label}:", f"  .word {value}"]
    for name, skill_id in IDS.items():
        lines += [f"Lull{name}IDLink:", f"  .byte {skill_id}"]
    return "\n".join(lines) + "\n"


def _build():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "w.s").write_text(_wrapper(), encoding="utf-8")
        run = lambda *a: subprocess.run(a, check=True, capture_output=True, text=True).stdout
        run(_tool("as"), "-mcpu=arm7tdmi", "-mthumb", "-mthumb-interwork",
            str(tmp / "w.s"), "-o", str(tmp / "w.o"))
        run(_tool("ld"), f"-Ttext={CODE_BASE:#x}", f"--defsym=SkillTester={SKILLTESTER:#x}",
            "-e", "Lull", str(tmp / "w.o"), "-o", str(tmp / "w.elf"))
        run(_tool("objcopy"), "-O", "binary", "-j", ".text", str(tmp / "w.elf"), str(tmp / "w.bin"))
        symbols = {}
        for line in run(_tool("nm"), str(tmp / "w.elf")).splitlines():
            parts = line.split()
            if len(parts) == 3:
                symbols[parts[2]] = int(parts[0], 16)
        return (tmp / "w.bin").read_bytes(), symbols


class LullExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not all(_tool(t) for t in ("as", "ld", "objcopy", "nm")):
            raise unittest.SkipTest("ARM binutils missing")
        try:
            from Tools.thumb_harness import Harness
        except ImportError as exc:
            raise unittest.SkipTest(f"thumb harness unavailable: {exc}")
        cls.Harness = Harness
        cls.code, cls.symbols = _build()

    def run_lull(self, lulls=(), rally=0, mag=0, weapon=PHYSICAL, opp_weapon=PHYSICAL, base=None):
        """Return {field: change} made to the rallied unit's battle stats."""
        owned = {IDS[name] for name in lulls}

        def skill_tester(lr, unit, skill_id):
            return int(unit == DEFENDER and skill_id in owned)

        h = self.Harness(self.code, intercept_calls=skill_tester)
        start = {k: v for k, (_, v) in BASE.items()}
        start.update(base or {})
        h.seed(ATTACKER, bytes(0x80))
        h.seed(DEFENDER, bytes(0x80))
        for field, (offset, _) in BASE.items():
            h.seed(ATTACKER + offset, struct.pack("<h", start[field]))
        h.seed(ATTACKER + FLAGS, bytes([rally, mag]))
        h.seed(ATTACKER + 0x4C, struct.pack("<I", weapon))
        h.seed(DEFENDER + 0x4C, struct.pack("<I", opp_weapon))
        stop = self.symbols["StopHere"] - CODE_BASE
        h.run(stop, regs={"r0": ATTACKER, "r1": DEFENDER, "lr": (CODE_BASE + stop) | 1},
              entry_offset=self.symbols["Lull"] - CODE_BASE)
        out = {}
        for field, (offset, _) in BASE.items():
            now = struct.unpack("<h", h.read(ATTACKER + offset, 2))[0]
            if now != start[field]:
                out[field] = now - start[field]
        return out

    def test_each_lull_alone_cancels_its_rally(self):
        cases = [
            ("Str", STR, {}, {"atk": -4}),
            ("Skl", SKL, {}, {"hit": -8, "crit": -2}),
            ("Spd", SPD, {}, {"as": -4, "avo": -8}),
            ("Def", DEF, {}, {"def": -4}),
            ("Res", RES, {"opp_weapon": MAGIC}, {"def": -4}),
            ("Lck", LUK, {}, {"hit": -4, "avo": -8, "cavo": -8}),
        ]
        for name, bit, extra, expected in cases:
            with self.subTest(name):
                self.assertEqual(self.run_lull([name], rally=bit, **extra), expected)

    def test_lull_mag_cancels_rally_mag_on_magic_weapons_only(self):
        self.assertEqual(self.run_lull(["Mag"], mag=1, weapon=MAGIC), {"atk": -4})
        self.assertEqual(self.run_lull(["Mag"], mag=1, weapon=MAGIC_SWORD), {"atk": -4})
        self.assertEqual(self.run_lull(["Mag"], mag=1, weapon=PHYSICAL), {})

    def test_lull_str_ignores_magic_weapons(self):
        self.assertEqual(self.run_lull(["Str"], rally=STR, weapon=MAGIC), {})

    def test_def_and_res_follow_the_opponents_weapon(self):
        self.assertEqual(self.run_lull(["Def"], rally=DEF, opp_weapon=MAGIC), {})
        self.assertEqual(self.run_lull(["Res"], rally=RES, opp_weapon=PHYSICAL), {})

    def test_no_lull_skill_changes_nothing(self):
        self.assertEqual(self.run_lull([], rally=0xFF, mag=1), {})

    def test_no_rally_changes_nothing(self):
        self.assertEqual(self.run_lull(list(IDS)), {})

    def test_lull_does_not_cancel_a_different_rally(self):
        self.assertEqual(self.run_lull(["Str"], rally=SPD | DEF | LUK | SKL), {})

    def test_lull_spectrum_alone_cancels_every_rally(self):
        self.assertEqual(
            self.run_lull(["Spectrum"], rally=STR | SKL | SPD | DEF | LUK),
            {"atk": -4, "hit": -12, "crit": -2, "as": -4, "avo": -16, "def": -4, "cavo": -8},
        )

    def test_rally_spectrum_is_cancelled_by_the_single_stat_lull(self):
        self.assertEqual(self.run_lull(["Str"], rally=SPEC), {"atk": -2})
        self.assertEqual(self.run_lull(["Spd"], rally=SPEC), {"as": -2, "avo": -4})

    def test_lull_spectrum_cancels_all_of_rally_spectrum(self):
        self.assertEqual(
            self.run_lull(["Spectrum"], rally=SPEC),
            {"atk": -2, "hit": -5, "crit": -1, "as": -2, "avo": -6, "def": -2, "cavo": -2},
        )

    def test_stacked_rally_and_spectrum(self):
        self.assertEqual(self.run_lull(["Str"], rally=STR | SPEC), {"atk": -6})
        self.assertEqual(self.run_lull(["Skl"], rally=SKL | SPEC), {"hit": -12, "crit": -3})

    def test_attack_speed_does_not_go_below_zero(self):
        self.assertEqual(self.run_lull(["Spd"], rally=SPD, base={"as": 3}), {"as": -3, "avo": -6})


class LullWiringTests(unittest.TestCase):
    def test_lull_skills_are_installed(self):
        text = (SKILLS / "StatModifierSkills.event").read_text(encoding="utf-8")
        self.assertRegex(text, r'(?m)^#include "LullSkills/LullSkills.event"')

    def test_lull_runs_right_after_the_vanilla_battle_calcs(self):
        lines = [l.strip() for l in LOOP.read_text(encoding="utf-8").splitlines()]
        vanilla = next(i for i, l in enumerate(lines) if l.startswith("POIN BC_DefRes"))
        lull = next((i for i, l in enumerate(lines) if re.match(r"POIN Lull\b", l)), None)
        self.assertIsNotNone(lull, "Lull is not in the pre-battle loop")
        self.assertGreater(lull, vanilla)
        self.assertFalse([l for l in lines[vanilla + 1:lull] if l.startswith("POIN")])


if __name__ == "__main__":
    unittest.main()
