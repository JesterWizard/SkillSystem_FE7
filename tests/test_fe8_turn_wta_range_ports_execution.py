"""Execute the turn-start weather, weapon triangle and range ports on a Thumb CPU."""
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_fe8_prebattle_ports_execution import _tool  # noqa: E402
from test_fe8_weather_stat_exp_ports_execution import Base, PLAY_ST, SKILL_ID, STOP, UNIT  # noqa: E402

SKILLS = ROOT / "EngineHacks/SkillSystem/Skills"
GET_UNIT, GET_WEAPON_TYPE = 0x08018D0C, 0x0801725C
TABLE, UNITS, CHAR, ACTION, MAP_PTR, ROWS, TILES = (
    0x02001000, 0x02002000, 0x02003000, 0x0203A85C, 0x0202E3E0, 0x02004000, 0x02004100)


def _code(path, words=()):
    source = (SKILLS / path).read_text(encoding="utf-8")
    source += "".join(f"\n.word {w:#x}" for w in words) + "\n"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "s.s").write_text(source, encoding="utf-8")
        for args in ((_tool("as"), "-mcpu=arm7tdmi", "-mthumb", str(tmp / "s.s"), "-o", str(tmp / "s.o")),
                     (_tool("objcopy"), "-O", "binary", str(tmp / "s.o"), str(tmp / "s.bin"))):
            subprocess.run(args, check=True, capture_output=True)
        return (tmp / "s.bin").read_bytes()


class WeatherTurnTests(Base):
    def weather(self, table, holders, turn=1, state=0):
        """holders: {deployment id: set of skill ids}. Returns the weather byte."""
        def call(lr, r0, r1):
            if lr & ~1 == GET_UNIT:
                return UNITS + 0x48 * r0 if r0 in holders else 0
            return int(r1 in holders[(r0 - UNITS) // 0x48])

        h = self.Harness(_code("TurnSkills/WeatherSkills/WeatherSkills.s", (TABLE, 0x09000001)),
                         intercept_calls=call)
        h.map_page(STOP)
        h.seed(TABLE, bytes(b for pair in table for b in pair) + b"\0\0")
        h.map_page(UNITS, 0x1000)
        for unit in holders:
            h.seed(UNITS + 0x48 * unit, struct.pack("<I", CHAR))
            h.seed(UNITS + 0x48 * unit + 0x0C, struct.pack("<I", state))
        h.seed(PLAY_ST + 0x10, struct.pack("<H", turn))
        h.seed(PLAY_ST + 0x15, b"\x03")
        h.run(STOP - 0x08000000, regs={"lr": STOP | 1})
        return h.read(PLAY_ST + 0x15, 1)[0]

    TABLE_ = [(11, 1), (12, 6), (13, 0)]

    def test_holder_sets_the_weather_on_turn_one_only(self):
        self.assertEqual(self.weather(self.TABLE_, {0x81: {12}}), 6)
        self.assertEqual(self.weather(self.TABLE_, {1: {12}}, turn=2), 3)
        self.assertEqual(self.weather(self.TABLE_, {1: set()}), 3)
        self.assertEqual(self.weather(self.TABLE_, {1: {12}}, state=0x04), 3, "dead")

    def test_later_entries_win(self):
        self.assertEqual(self.weather(self.TABLE_, {1: {11}, 2: {12}}), 6)
        self.assertEqual(self.weather(self.TABLE_, {1: {11, 13}}), 0)


class NonconformingTests(Base):
    def triangle(self, owners):
        h = self.harness("WTASkills/Nonconforming/Nonconforming.s", True)
        h._intercept = lambda lr, r0, r1: int(r0 in owners and r1 == SKILL_ID)
        h.seed(UNIT + 0x53, struct.pack("<bb", 15, 1))
        h.seed(UNIT + 0x80 + 0x53, struct.pack("<bb", -15, -1))
        self.call(h, UNIT, UNIT + 0x80)
        return (struct.unpack("<bb", h.read(UNIT + 0x53, 2))
                + struct.unpack("<bb", h.read(UNIT + 0x80 + 0x53, 2)))

    def test_inverts_once_whoever_holds_it(self):
        for owners in ({UNIT}, {UNIT + 0x80}, {UNIT, UNIT + 0x80}):
            self.assertEqual(self.triangle(owners), (-15, -1, 15, 1))
        self.assertEqual(self.triangle(set()), (15, 1, -15, -1))


class RangeTests(Base):
    def max_range(self, name, weapon_type, base=2, terrain=0x0A, moved=6, actor=1):
        h = self.Harness(_code(f"RangeSkills/{name}/{name}.s"),
                         intercept_calls=lambda lr, r0, r1: weapon_type)
        h.map_page(STOP)
        h.map_page(UNIT, 0x100)
        h.seed(UNIT + 0x0B, b"\x01")
        h.seed(UNIT + 0x10, bytes([3, 2]))
        h.seed(MAP_PTR, struct.pack("<I", ROWS))
        h.seed(ROWS + 4 * 2, struct.pack("<I", TILES))
        h.seed(TILES + 3, bytes([terrain]))
        h.seed(ACTION + 0x0C, bytes([actor]))
        h.seed(ACTION + 0x10, bytes([moved]))
        word = h.run(STOP - 0x08000000,
                     regs={"r0": UNIT, "r1": 1, "r2": 0x00020000 | base, "lr": STOP | 1})["r0"]
        self.assertEqual(word >> 16, 2, "min range is untouched")
        return word & 0xFFFF

    def test_high_ground(self):
        for weapon, expected in ((3, 4), (5, 4), (6, 4), (7, 4), (0, 2), (4, 2)):
            with self.subTest(weapon=weapon):
                self.assertEqual(self.max_range("HighGround", weapon), expected)
        self.assertEqual(self.max_range("HighGround", 3, terrain=0x01), 2)
        self.assertEqual(self.max_range("HighGround", 3, base=14), 15)

    def test_running_start(self):
        for moved, expected in ((0, 2), (1, 2), (2, 3), (7, 5)):
            with self.subTest(moved=moved):
                self.assertEqual(self.max_range("RunningStart", 3, moved=moved), expected)
        self.assertEqual(self.max_range("RunningStart", 5), 2, "bows only")
        self.assertEqual(self.max_range("RunningStart", 3, actor=2), 2, "another unit's move")


class WiringTests(unittest.TestCase):
    def test_installed(self):
        loops = ROOT / "EngineHacks/Necessary/CalcLoops"
        for path, needle in (("TurnLoop/Installer.event", "ClearBwlRallies WeatherSkills"),
                             ("WTACalcLoop/WTACalcLoop.event", "POIN Nonconforming"),
                             ("RangeCalcLoop/RangeCalcLoop.event", "RangeSkill(HighGroundID, HighGroundBonus)"),
                             ("RangeCalcLoop/RangeCalcLoop.event", "RangeSkill(RunningStartID, RunningStartBonus)")):
            with self.subTest(needle):
                self.assertIn(needle, (loops / path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
