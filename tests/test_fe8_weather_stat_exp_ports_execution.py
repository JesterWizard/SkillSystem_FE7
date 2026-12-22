"""Execute the weather, stat and EXP skills ported from FE8 on a Thumb CPU.

SkillTester is answered by the test. Wiring is checked from the event files;
HeavyMetal is an EA macro with no .s, so only its wiring is checked.
"""
import struct
import sys
import tempfile
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_fe8_prebattle_ports_execution import _tool  # noqa: E402

SKILLS = ROOT / "EngineHacks/SkillSystem/Skills"
NECESSARY = ROOT / "EngineHacks/Necessary"
SKILLTESTER, SKILL_ID = 0x09000001, 7
UNIT, PLAY_ST, STOP = 0x02000000, 0x0202BBF8, 0x08000FF0


def _assemble(relative):
    source = (SKILLS / relative).read_text(encoding="utf-8")
    source += f"\n.word {SKILLTESTER:#x}\n.word {SKILL_ID}\n"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "s.s").write_text(source, encoding="utf-8")
        for args in ((_tool("as"), "-mcpu=arm7tdmi", "-mthumb", str(tmp / "s.s"), "-o", str(tmp / "s.o")),
                     (_tool("objcopy"), "-O", "binary", str(tmp / "s.o"), str(tmp / "s.bin"))):
            subprocess.run(args, check=True, capture_output=True)
        return (tmp / "s.bin").read_bytes()


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (_tool("as") and _tool("objcopy")):
            raise unittest.SkipTest("ARM binutils missing")
        try:
            from Tools.thumb_harness import Harness
        except ImportError as exc:
            raise unittest.SkipTest(f"thumb harness unavailable: {exc}")
        cls.Harness = Harness

    def harness(self, relative, has_skill):
        h = self.Harness(_assemble(relative), intercept_calls=lambda lr, r0, r1: int(has_skill and r1 == SKILL_ID))
        h.map_page(STOP)
        h.map_page(UNIT, 0x100)
        h.map_page(PLAY_ST, 0x20)
        return h

    def call(self, h, r0, r1):
        return h.run(STOP - 0x08000000, regs={"r0": r0, "r1": r1, "lr": STOP | 1})["r0"]


class WeatherTests(Base):
    def attack_speed(self, name, weather, has_skill=True):
        h = self.harness(f"PreBattleSkills/{name}/{name}.s", has_skill)
        h.seed(PLAY_ST + 0x15, bytes([weather]))
        h.seed(UNIT + 0x5E, struct.pack("<h", 9))
        self.call(h, UNIT, UNIT)
        return struct.unpack("<h", h.read(UNIT + 0x5E, 2))[0]

    def test_rush_skills_double_speed_in_their_weather_only(self):
        for name, weather in (("SandRush", 6), ("SlushRush", 1), ("SwiftSwim", 4)):
            with self.subTest(name):
                self.assertEqual(self.attack_speed(name, weather), 18)
                self.assertEqual(self.attack_speed(name, 0), 9)
                self.assertEqual(self.attack_speed(name, weather, has_skill=False), 9)

    def attack(self, weather, weapon, has_skill=True):
        h = self.harness("PreBattleSkills/SolarPower/SolarPower.s", has_skill)
        h.seed(PLAY_ST + 0x15, bytes([weather]))
        h.seed(UNIT + 0x47, bytes([13]))
        h.seed(UNIT + 0x4C, struct.pack("<I", weapon))
        h.seed(UNIT + 0x5A, struct.pack("<h", 20))
        self.call(h, UNIT, UNIT)
        return struct.unpack("<h", h.read(UNIT + 0x5A, 2))[0]

    def test_solar_power(self):
        self.assertEqual(self.attack(5, 0x02), 23)
        self.assertEqual(self.attack(5, 0x41), 23)
        self.assertEqual(self.attack(5, 0x01), 20)
        self.assertEqual(self.attack(0, 0x02), 20)
        self.assertEqual(self.attack(5, 0x02, has_skill=False), 20)


class SpeedBoostTests(Base):
    def move(self, turn, has_skill=True):
        h = self.harness("StatModifierSkills/SpeedBoost/SpeedBoost.s", has_skill)
        h.seed(PLAY_ST + 0x10, struct.pack("<H", turn))
        return self.call(h, 5, UNIT)

    def test_move_grows_each_turn_up_to_six(self):
        for turn, expected in ((0, 5), (1, 5), (2, 6), (6, 10), (7, 11), (8, 11), (30, 11)):
            with self.subTest(turn=turn):
                self.assertEqual(self.move(turn), expected)
        self.assertEqual(self.move(7, has_skill=False), 5)


class VeteranTests(Base):
    def test_experience_is_multiplied_by_one_and_a_half(self):
        for has_skill, exp, expected in ((True, 30, 45), (True, 1, 1), (True, 0, 0), (False, 30, 30)):
            h = self.harness("EXPSkills/Veteran/Veteran.s", has_skill)
            self.assertEqual(self.call(h, exp, UNIT), expected)


class WiringTests(unittest.TestCase):
    def words(self, path):
        out = set()
        for line in (NECESSARY / path).read_text(encoding="utf-8").splitlines():
            line = line.split("//")[0].strip()
            if line.startswith("POIN"):
                out.update(line.split()[1:])
        return out

    def test_ports_are_reachable(self):
        for path, names in (
            ("CalcLoops/PreBattleCalcLoop/PreBattleCalcLoop.event",
             ["SandRush", "SlushRush", "SwiftSwim", "SolarPower"]),
            ("CalcLoops/EXPCalcLoop/EXPCalcLoop.event", ["Veteran"]),
            ("StatGetters/Movement.event", ["prSpeedBoost"]),
            ("StatGetters/Constitution.event", ["prSkillHeavyMetal"]),
        ):
            for name in names:
                with self.subTest(name):
                    self.assertIn(name, self.words(path))


if __name__ == "__main__":
    unittest.main()
