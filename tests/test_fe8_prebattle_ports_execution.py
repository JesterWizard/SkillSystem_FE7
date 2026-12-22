"""Execute the pre-battle skills ported from FE8 on a Thumb CPU.

Each .s is assembled on its own, with SkillTester and GetItemData answered by
the test. This checks arithmetic and branches, not that lyn placed the routine
in the ROM.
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

SKILLS = ROOT / "EngineHacks/SkillSystem/Skills/PreBattleSkills"
LOOP = ROOT / "EngineHacks/Necessary/CalcLoops/PreBattleCalcLoop/PreBattleCalcLoop.event"
PORTS = ["SuperLuck", "Technician", "LadyBlade", "Decapitator", "StoneBody", "TrueStrike",
         "LunarBrace", "Merciless", "NoGuard", "CriticalPierce", "WonderGuard"]

SKILLTESTER, GET_ITEM = 0x09000001, 0x080174AD
SKILL_ID = 7
ACTOR, TARGET = 0x0203A3F0, 0x0203A470
BATTLE_DATA, CHAR, CLASS, ITEM = 0x0203A3D8, 0x02001000, 0x02001100, 0x02001200
STOP = 0x08000FF0
STATS = {"atk": 0x5A, "def": 0x5C, "hit": 0x60, "crit": 0x66, "cavo": 0x68}
START = {"atk": 20, "def": 10, "hit": 100, "crit": 5, "cavo": 8}
PHYSICAL, MAGIC, MAGIC_SWORD = 0x01, 0x02, 0x41
FEMALE = 0x4000


def _tool(name):
    win = Path(r"C:\devkitPro\devkitARM\bin") / f"arm-none-eabi-{name}.exe"
    return str(win) if win.exists() else shutil.which(f"arm-none-eabi-{name}")


def _assemble(name):
    source = (SKILLS / name / f"{name}.s").read_text(encoding="utf-8")
    source += f"\n.word {SKILLTESTER:#x}\n.word {SKILL_ID}\n"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "s.s").write_text(source, encoding="utf-8")
        for args in ((_tool("as"), "-mcpu=arm7tdmi", "-mthumb", str(tmp / "s.s"), "-o", str(tmp / "s.o")),
                     (_tool("objcopy"), "-O", "binary", str(tmp / "s.o"), str(tmp / "s.bin"))):
            subprocess.run(args, check=True, capture_output=True)
        return (tmp / "s.bin").read_bytes()


class Battle:
    """Synthetic actor and target battle units; `unit` is whose pass it is."""

    def __init__(self, unit=ACTOR):
        self.unit = unit
        self.foe = TARGET if unit == ACTOR else ACTOR
        self.memory = {}
        for who in (ACTOR, TARGET):
            self.put(who, "<II", CHAR, CLASS)
            for name, offset in STATS.items():
                self.put(who + offset, "<h", START[name])
        self.put(BATTLE_DATA, "<B", 1)
        self.put(CHAR + 0x28, "<I", 0)
        self.put(CLASS + 0x28, "<I", 0)
        self.put(ITEM + 0x15, "<B", 9)
        self.put(ITEM + 0x1C, "<B", 1)

    def put(self, address, fmt, *values):
        for i, byte in enumerate(struct.pack(fmt, *values)):
            self.memory[address + i] = byte


class PortExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (_tool("as") and _tool("objcopy")):
            raise unittest.SkipTest("ARM binutils missing")
        try:
            from Tools.thumb_harness import Harness
        except ImportError as exc:
            raise unittest.SkipTest(f"thumb harness unavailable: {exc}")
        cls.Harness = Harness
        cls.code = {}

    def run_skill(self, name, battle, owners=()):
        """Return {stat: change} on the unit whose pass it is."""
        code = self.code.setdefault(name, _assemble(name))

        def call(lr, r0, r1):
            if lr & ~1 == GET_ITEM & ~1:
                return ITEM
            return int(r0 in owners and r1 == SKILL_ID)

        h = self.Harness(code, intercept_calls=call)
        h.map_page(ACTOR, 0x100)
        h.map_page(CHAR, 0x300)
        for address, byte in battle.memory.items():
            h.seed(address, bytes([byte]))
        before = {k: struct.unpack("<h", h.read(battle.unit + o, 2))[0] for k, o in STATS.items()}
        h.map_page(STOP)
        h.run(STOP - 0x08000000, regs={"r0": battle.unit, "r1": battle.foe, "lr": STOP | 1})
        out = {}
        for key, offset in STATS.items():
            now = struct.unpack("<h", h.read(battle.unit + offset, 2))[0]
            if now != before[key]:
                out[key] = now - before[key]
        return out

    def test_nothing_happens_without_the_skill(self):
        for name in PORTS:
            with self.subTest(name):
                b = Battle(TARGET)
                b.put(CHAR + 0x28, "<I", FEMALE)
                b.put(b.foe + 0x30, "<B", 1)
                b.put(b.unit + 0x1A, "<b", 12)
                b.put(b.unit + 0x48, "<H", 1)
                b.put(b.unit + 0x17, "<BB", 12, 3)
                self.assertEqual(self.run_skill(name, b), {})

    def test_super_luck(self):
        b = Battle()
        b.put(ACTOR + 0x19, "<B", 17)
        self.assertEqual(self.run_skill("SuperLuck", b, {ACTOR}), {"crit": 12})

    def test_technician_only_boosts_e_rank(self):
        for rank, expected in ((1, {"atk": 4}), (0, {}), (31, {})):
            with self.subTest(rank=rank):
                b = Battle()
                b.put(ACTOR + 0x48, "<H", 0x2E01)
                b.put(ITEM + 0x1C, "<B", rank)
                self.assertEqual(self.run_skill("Technician", b, {ACTOR}), expected)

    def test_lady_blade_needs_a_female_unit(self):
        for ability, expected in ((FEMALE, {"atk": 9}), (0, {})):
            b = Battle()
            b.put(ACTOR + 0x48, "<H", 0x2E01)
            b.put(CLASS + 0x28, "<I", ability)
            self.assertEqual(self.run_skill("LadyBlade", b, {ACTOR}), expected)

    def test_decapitator_at_around_half_hp(self):
        cases = ((20, {}), (11, {"atk": 9}), (10, {"atk": 10, "hit": 80, "crit": 80}),
                 (9, {"atk": 11, "hit": 80, "crit": 80}))
        for hp, expected in cases:
            with self.subTest(hp=hp):
                b = Battle()
                b.put(TARGET + 0x12, "<BB", 20, hp)
                self.assertEqual(self.run_skill("Decapitator", b, {ACTOR}), expected)

    def test_opponent_readers_skip_the_stat_screen(self):
        b = Battle()
        b.put(BATTLE_DATA, "<B", 4)
        b.put(TARGET + 0x12, "<BB", 20, 5)
        self.assertEqual(self.run_skill("Decapitator", b, {ACTOR}), {})

    def test_merciless_needs_poison(self):
        for status, expected in ((0x31, {"crit": 250}), (0x02, {}), (0, {})):
            b = Battle()
            b.put(TARGET + 0x30, "<B", status)
            self.assertEqual(self.run_skill("Merciless", b, {ACTOR}), expected)

    def test_no_guard_works_from_either_side(self):
        for owner in (ACTOR, TARGET):
            self.assertEqual(self.run_skill("NoGuard", Battle(), {owner}), {"hit": 155})

    def test_critical_pierce_is_read_from_the_foe(self):
        self.assertEqual(self.run_skill("CriticalPierce", Battle(TARGET), {ACTOR}), {"cavo": -8})
        self.assertEqual(self.run_skill("CriticalPierce", Battle(TARGET), {TARGET}), {})

    def test_stone_body(self):
        cases = ((12, 9, PHYSICAL, {"def": 3}), (9, 9, PHYSICAL, {}), (8, 9, PHYSICAL, {}),
                 (12, 9, MAGIC, {}), (12, 9, MAGIC_SWORD, {}))
        for own, foe, weapon, expected in cases:
            with self.subTest(own=own, weapon=weapon):
                b = Battle()
                b.put(ACTOR + 0x1A, "<b", own)
                b.put(TARGET + 0x1A, "<b", foe)
                b.put(TARGET + 0x4C, "<I", weapon)
                self.assertEqual(self.run_skill("StoneBody", b, {ACTOR}), expected)

    def test_true_strike_uses_the_lower_defense(self):
        cases = ((12, 3, PHYSICAL, {"def": -9}), (3, 12, PHYSICAL, {}), (3, 12, MAGIC, {"def": -9}),
                 (12, 3, MAGIC_SWORD, {}), (7, 7, PHYSICAL, {}), (30, 0, PHYSICAL, {"def": -10}))
        for defense, res, weapon, expected in cases:
            with self.subTest(defense=defense, res=res, weapon=weapon):
                b = Battle(TARGET)
                b.put(TARGET + 0x17, "<BB", defense, res)
                b.put(ACTOR + 0x4C, "<I", weapon)
                self.assertEqual(self.run_skill("TrueStrike", b, {ACTOR}), expected)

    def test_lunar_brace_only_when_initiating(self):
        self.assertEqual(self.run_skill("LunarBrace", Battle(TARGET), {ACTOR}), {"def": -3})
        self.assertEqual(self.run_skill("LunarBrace", Battle(ACTOR), {TARGET}), {})

    def test_wonder_guard_blocks_matching_weapon_types_only(self):
        for mine, expected in ((0, {"atk": -20}), (1, {})):
            b = Battle()
            b.put(ACTOR + 0x50, "<B", mine)
            b.put(TARGET + 0x50, "<B", 0)
            self.assertEqual(self.run_skill("WonderGuard", b, {TARGET}), expected)


class PortWiringTests(unittest.TestCase):
    def test_every_port_is_in_the_pre_battle_loop(self):
        looped = set()
        for line in LOOP.read_text(encoding="utf-8").splitlines():
            if re.match(r"\s*POIN\b", line):
                looped.update(line.split("//")[0].split()[1:])
        installer = (SKILLS / "PreBattleSkills.event").read_text(encoding="utf-8")
        for name in PORTS:
            with self.subTest(name):
                self.assertIn(name, looped)
                self.assertIn(f'#include "{name}/{name}.lyn.event"', installer)


if __name__ == "__main__":
    unittest.main()
