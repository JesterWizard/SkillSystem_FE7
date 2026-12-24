"""Execute the post-stats hook and the skills that run in it on a Thumb CPU."""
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
from test_fe8_weather_stat_exp_ports_execution import Base, SKILL_ID, STOP  # noqa: E402

PB = ROOT / "EngineHacks/SkillSystem/Skills/PreBattleSkills"
CLEAN = ROOT / "FE7_clean.gba"
ACTOR, TARGET, BATTLE_DATA = 0x0203A3F0, 0x0203A470, 0x0203A3D8
MAP_SIZE, MAP_PTR, ROWS, TILES = 0x0202E3D8, 0x0202E3DC, 0x02001000, 0x02001100
LIST, FIRST, SECOND, EFFECTIVE = 0x02002000, 0x09000101, 0x09000201, 0x080289FD


class HookTests(Base):
    def test_hook_runs_the_list_for_both_sides_then_the_vanilla_calls(self):
        source = (PB / "PostStats/PostStatsLoop.s").read_text(encoding="utf-8")
        source += f"\n.word {LIST:#x}\n"
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "s.s").write_text(source, encoding="utf-8")
            for args in ((_tool("as"), "-mcpu=arm7tdmi", "-mthumb", str(tmp / "s.s"), "-o", str(tmp / "s.o")),
                         (_tool("objcopy"), "-O", "binary", str(tmp / "s.o"), str(tmp / "s.bin"))):
                subprocess.run(args, check=True, capture_output=True)
            code = (tmp / "s.bin").read_bytes()
        calls = []
        h = self.Harness(code, intercept_calls=lambda lr, r0, r1: calls.append((lr | 1, r0, r1)) or 0)
        h.seed(LIST, struct.pack("<III", FIRST, SECOND, 0))
        h.map_page(0x08028000)
        back = 0x0802844C - 0x08000000
        h.map_page(0x08000000 + back)
        regs = h.run(back, regs={"r4": TARGET, "r5": ACTOR, "r6": 0x66, "r7": 0x77})
        self.assertEqual(calls, [
            (FIRST, ACTOR, TARGET), (FIRST, TARGET, ACTOR),
            (SECOND, ACTOR, TARGET), (SECOND, TARGET, ACTOR),
            (EFFECTIVE, ACTOR, TARGET), (EFFECTIVE, TARGET, ACTOR),
        ])
        self.assertEqual((regs["r4"], regs["r5"], regs["r6"], regs["r7"]), (TARGET, ACTOR, 0x66, 0x77))

    @unittest.skipUnless(CLEAN.exists(), "clean ROM missing")
    def test_hook_replaces_exactly_the_two_effective_stat_calls(self):
        rom = CLEAN.read_bytes()
        # adds r0,r5; adds r1,r4; bl; adds r0,r4; adds r1,r5; bl
        words = struct.unpack("<8H", rom[0x2843C:0x2844C])
        self.assertEqual((words[0], words[1], words[4], words[5]), (0x1C28, 0x1C21, 0x1C20, 0x1C29))


class PostStatsSkillTests(Base):
    def run_skill(self, name, owner=ACTOR, seed=(), unit=ACTOR, config=1):
        foe = TARGET if unit == ACTOR else ACTOR
        source = f"PreBattleSkills/{name}/{name}.s"
        h = self.harness(source, True)
        h._intercept = lambda lr, r0, r1: int(r0 == owner and r1 == SKILL_ID)
        h.seed(BATTLE_DATA, struct.pack("<H", config))
        h.map_page(ACTOR, 0x100)
        for who in (ACTOR, TARGET):
            h.seed(who + 0x12, bytes([30, 30]))
            h.seed(who + 0x5A, struct.pack("<hhh", 20, 8, 10))  # attack, defense, AS
        h.map_page(ROWS, 0x200)
        h.seed(MAP_SIZE, struct.pack("<hh", 8, 8))
        h.seed(MAP_PTR, struct.pack("<I", ROWS))
        for y in range(8):
            h.seed(ROWS + 4 * y, struct.pack("<I", TILES + 8 * y))
        for address, data in seed:
            h.seed(address, data)
        before = struct.unpack("<h", h.read(unit + 0x5A, 2))[0]
        self.call(h, unit, foe)
        return struct.unpack("<h", h.read(unit + 0x5A, 2))[0] - before

    def speed(self, mine, foe):
        return [(ACTOR + 0x5E, struct.pack("<h", mine)), (TARGET + 0x5E, struct.pack("<h", foe))]

    def test_analytic(self):
        for mine, foe, expected in ((12, 10, 0), (10, 10, 0), (9, 10, 5), (7, 10, 5), (6, 10, 10)):
            with self.subTest(mine=mine, foe=foe):
                self.assertEqual(self.run_skill("Analytic", seed=self.speed(mine, foe)), expected)

    def test_catching_up(self):
        for mine, foe, expected in ((10, 13, 0), (10, 14, 0), (10, 15, 1), (10, 19, 5), (15, 10, 0)):
            with self.subTest(foe=foe):
                self.assertEqual(self.run_skill("CatchingUp", seed=self.speed(mine, foe)), expected)

    def test_nothing_outside_a_battle_or_without_the_skill(self):
        for name in ("Analytic", "CatchingUp", "Flank", "Multiscale"):
            with self.subTest(name):
                self.assertEqual(self.run_skill(name, seed=self.speed(5, 20), config=4), 0)
                self.assertEqual(self.run_skill(name, owner=0, seed=self.speed(5, 20)), 0)

    def flank(self, holder, foe, ally_at, ally_id, holder_id=1):
        seed = [(ACTOR + 0x10, bytes(holder)), (TARGET + 0x10, bytes(foe)), (ACTOR + 0x0B, bytes([holder_id]))]
        if ally_at:
            seed.append((TILES + 8 * ally_at[1] + ally_at[0], bytes([ally_id])))
        return self.run_skill("Flank", seed=seed)

    def test_flank(self):
        # attack 20 against defense 8: half of 12 is added
        for foe, far in (((4, 3), (5, 3)), ((2, 3), (1, 3)), ((3, 4), (3, 5)), ((3, 2), (3, 1))):
            with self.subTest(foe=foe):
                self.assertEqual(self.flank((3, 3), foe, far, 2), 6)
        self.assertEqual(self.flank((3, 3), (4, 3), (5, 3), 0x41), 6, "green ally")
        self.assertEqual(self.flank((3, 3), (4, 3), (5, 3), 0x82), 0, "enemy")
        self.assertEqual(self.flank((3, 3), (4, 3), (5, 3), 1), 0, "own old tile")
        self.assertEqual(self.flank((3, 3), (4, 3), None, 0), 0, "empty")
        self.assertEqual(self.flank((3, 3), (5, 3), (7, 3), 2), 0, "range 2")
        self.assertEqual(self.flank((1, 3), (0, 3), None, 0), 0, "past the edge")

    def test_multiscale_halves_damage_at_full_hp_only(self):
        self.assertEqual(self.run_skill("Multiscale", owner=TARGET), -6)
        self.assertEqual(self.run_skill("Multiscale", owner=TARGET, seed=[(TARGET + 0x13, bytes([29]))]), 0)
        self.assertEqual(self.run_skill("Multiscale", owner=ACTOR), 0)


class WiringTests(unittest.TestCase):
    def test_list_holds_the_four_skills(self):
        text = (PB / "PreBattleSkills.event").read_text(encoding="utf-8")
        self.assertIn("ORG 0x2843C\njumpToHack(PostStatsLoop)", text.replace("\r\n", "\n"))
        self.assertIn("POIN Analytic CatchingUp FactionSlayer Flank Swarm SteadyBrawler KeenFighter Multiscale", text)


if __name__ == "__main__":
    unittest.main()
