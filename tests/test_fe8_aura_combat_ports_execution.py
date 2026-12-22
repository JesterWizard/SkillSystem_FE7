"""Execute the Plus/Minus, PastelVeil, PoisonPoint, FactionSlayer, Swarm and ArmsMaster ports."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_fe8_turn_wta_range_ports_execution import SKILLS, _code  # noqa: E402
from Tools.thumb_harness import symbol_offsets  # noqa: E402
from test_fe8_weather_stat_exp_ports_execution import Base, STOP  # noqa: E402

GET_UNIT, CROSS = 0x08018D0C, 0x08018D68
BATTLE, SIZE, MAP_UNIT, MAP_TERRAIN = 0x0203A3D8, 0x0202E3D8, 0x0202E3DC, 0x0202E3E0
UNITS, TARGET, CHARS, LIST = 0x02001000, 0x02002000, 0x02003000, 0x02003100
UROWS, TROWS, TILES = 0x02004000, 0x02004100, 0x02004200
TESTER = 0x09000001


class Game(Base):
    """A 5x5 map and a unit array. `skills` is {unit address: set of IDs}."""

    def build(self, path, words, skills, units=None, aura=False, crossable=()):
        self.skills = skills

        def call(lr, r0, r1):
            target = lr & ~1
            if target == GET_UNIT:
                return UNITS + 0x48 * r0
            if target == CROSS:
                return int(r1 in crossable)
            if aura is not False:
                return int(aura)
            return int(r1 in self.skills.get(r0, ()))

        h = self.Harness(_code(path, words), intercept_calls=call)
        h.map_page(STOP)
        h.map_page(UNITS, 0x1000)
        h.seed(SIZE, struct.pack("<hhII", 5, 5, UROWS, 0))
        h.seed(MAP_TERRAIN, struct.pack("<I", TROWS))
        for y in range(5):
            h.seed(UROWS + 4 * y, struct.pack("<I", TILES + 8 * y))
            h.seed(TROWS + 4 * y, struct.pack("<I", TILES + 0x100 + 8 * y))
        for addr, (dep, x, y) in (units or {}).items():
            h.seed(addr + 0x0B, bytes([dep]))
            h.seed(addr + 0x10, bytes([x, y]))
            h.seed(TILES + 8 * y + x, bytes([dep]))
        h.seed(BATTLE, struct.pack("<HB", 1, 1))
        return h

    def go(self, h, r0, r1=0):
        return h.run(STOP - 0x08000000, regs={"r0": r0, "r1": r1, "lr": STOP | 1})


def u(dep):
    return UNITS + 0x48 * dep


class PlusMinusTests(Game):
    def stat(self, mine, ally, x=2, ally_dep=2):
        h = self.build("StatModifierSkills/PlusMinus/PlusMinus.s", (TESTER, 7, 8),
                       {u(1): mine, u(ally_dep): ally},
                       {u(1): (1, 1, 2), u(ally_dep): (ally_dep, x, 2)})
        out = self.go(h, 10, u(1))
        self.assertEqual(out["r1"], u(1))
        return out["r0"]

    def test_boost_needs_the_partner_next_door(self):
        self.assertEqual(self.stat({7}, {8}), 14)
        self.assertEqual(self.stat({8}, {7}), 14)
        self.assertEqual(self.stat({7}, {7}), 10)
        self.assertEqual(self.stat(set(), {8}), 10)
        self.assertEqual(self.stat({7}, {8}, x=3), 10, "two tiles away")
        self.assertEqual(self.stat({7}, {8}, ally_dep=0x81), 10, "foe")


class PastelVeilTests(Game):
    def status(self, aura=True, status=0x31, config=1):
        h = self.build("AuraSkills/PastelVeil/PastelVeil.s", (TESTER, 7), {}, aura=aura)
        h.seed(BATTLE, struct.pack("<H", config))
        h.seed(TARGET + 0x0B, b"\x01")
        for addr in (TARGET, u(1)):
            h.seed(addr + 0x30, bytes([status]))
        self.go(h, TARGET)
        return h.read(TARGET + 0x30, 1)[0], h.read(u(1) + 0x30, 1)[0]

    def test_cures_only_poison_in_real_battles(self):
        self.assertEqual(self.status(), (0, 0))
        self.assertEqual(self.status(aura=False), (0x31, 0x31))
        self.assertEqual(self.status(status=0x32), (0x32, 0x32))
        self.assertEqual(self.status(config=2), (0x31, 0x31))


class PoisonPointTests(Game):
    def statuses(self, holders, hp=10, rng=1, status=0, target=True):
        h = self.build("PostBattleSkills/PoisonPoint/PoisonPoint.s", (TESTER, 7),
                       {u(d): {7} for d in holders})
        h.seed(BATTLE + 2, bytes([rng]))
        h.seed(TARGET + 0x0B, b"\x02")
        for d in (1, 2):
            h.seed(u(d) + 0x13, bytes([hp]))
            h.seed(u(d) + 0x30, bytes([status]))
        self.go(h, u(1), TARGET if target else 0)
        return h.read(u(1) + 0x30, 1)[0], h.read(u(2) + 0x30, 1)[0]

    def test_poisons_the_foe_after_melee(self):
        self.assertEqual(self.statuses({1}), (0, 0x31))
        self.assertEqual(self.statuses({2}), (0x31, 0))
        self.assertEqual(self.statuses(set()), (0, 0))
        self.assertEqual(self.statuses({1}, rng=2), (0, 0))
        self.assertEqual(self.statuses({1}, hp=0), (0, 0))
        self.assertEqual(self.statuses({1}, status=0x22), (0x22, 0x22))
        self.assertEqual(self.statuses({1}, target=False), (0, 0))


class FactionSlayerTests(Game):
    def attack(self, has=True, char=5, listed=b"\x04\x05\0", atk=20, defence=8):
        h = self.build("PreBattleSkills/FactionSlayer/FactionSlayer.s", (TESTER, 7, LIST),
                       {UNITS: {7} if has else set()})
        h.seed(LIST, listed)
        h.seed(CHARS + 4, bytes([char]))
        h.seed(TARGET, struct.pack("<I", CHARS))
        h.seed(TARGET + 0x5C, struct.pack("<H", defence))
        h.seed(UNITS + 0x5A, struct.pack("<H", atk))
        self.go(h, UNITS, TARGET)
        return struct.unpack("<H", h.read(UNITS + 0x5A, 2))[0]

    def test_doubles_damage_against_listed_characters(self):
        self.assertEqual(self.attack(), 32)
        self.assertEqual(self.attack(has=False), 20)
        self.assertEqual(self.attack(char=6), 20)
        self.assertEqual(self.attack(listed=b"\0"), 20)
        self.assertEqual(self.attack(atk=5), 5)


class SwarmTests(Game):
    HOLDER, FOE = u(1), u(0x81)

    def attack(self, others=(), crossable=(), has=True, rng=1, config=1, holder_old=None):
        units = {self.HOLDER: (1, 1, 2), self.FOE: (0x81, 2, 2)}
        for i, (x, y) in enumerate(others):
            units[u(2 + i)] = (2 + i, x, y)
        h = self.build("PreBattleSkills/Swarm/Swarm.s", (TESTER, 7),
                       {self.HOLDER: {7} if has else set()}, units, crossable=crossable)
        for y in range(5):
            h.seed(TILES + 0x100 + 8 * y, bytes(8))
        if holder_old:
            h.seed(TILES + 8 * holder_old[1] + holder_old[0], b"\x01")
        h.seed(BATTLE, struct.pack("<HB", config, rng))
        h.seed(self.HOLDER + 0x5A, struct.pack("<H", 20))
        h.seed(self.FOE + 0x5C, struct.pack("<H", 8))
        self.go(h, self.HOLDER, self.FOE)
        return struct.unpack("<H", h.read(self.HOLDER + 0x5A, 2))[0]

    FULL = ((3, 2), (2, 1), (2, 3))

    def test_surrounded_foe_takes_double(self):
        self.assertEqual(self.attack(others=self.FULL, crossable={0}), 32)
        self.assertEqual(self.attack(), 32, "no walkable neighbour")
        self.assertEqual(self.attack(others=self.FULL[:2], crossable={0}), 20)
        self.assertEqual(self.attack(others=self.FULL, has=False), 20)
        self.assertEqual(self.attack(others=self.FULL, rng=2), 20)
        self.assertEqual(self.attack(others=self.FULL, config=4), 20)

    def test_holders_old_tile_counts_as_open(self):
        self.assertEqual(self.attack(others=self.FULL[:2], crossable={0},
                                     holder_old=(2, 3)), 20)


class ArmsMasterTests(Base):
    def wexp(self, held):
        ids = {"Discipline": 1, "Plus": 2, "ArmsMaster": 3}
        h = self.Harness(_code("StandaloneSkills/Discipline/Discipline.s", (TESTER, 1, 2, 3)),
                         intercept_calls=lambda lr, r0, r1: int(r1 in {ids[n] for n in held}))
        h.map_page(STOP)
        h.map_page(UNITS, 0x1000)
        h.seed(UNITS + 0x7B, b"\x02")
        off = symbol_offsets(SKILLS / "StandaloneSkills/Discipline/Discipline.s")
        regs = {"r0": 3, "r1": UNITS + 0x7B, "r6": 10, "r7": UNITS, "lr": STOP | 1}
        if "ArmsMaster" in held:        # leaves through the S-rank skip
            return h.run(off["DisciplinePlusDone"], regs=regs)["r6"]
        return h.run(STOP - 0x08000000, regs=regs)["r6"]

    def test_arms_master_keeps_single_wexp(self):
        self.assertEqual(self.wexp(set()), 16)
        self.assertEqual(self.wexp({"Discipline"}), 22)
        self.assertEqual(self.wexp({"ArmsMaster"}), 16)
        self.assertEqual(self.wexp({"ArmsMaster", "Discipline"}), 22)


class WiringTests(unittest.TestCase):
    def test_installed(self):
        root = ROOT / "EngineHacks"
        for path, needle in (
                ("Necessary/CalcLoops/PreBattleCalcLoop/PreBattleCalcLoop.event", "POIN PastelVeil"),
                ("Necessary/CalcLoops/PreBattleCalcLoop/PreBattleCalcLoop.event", "AuraSkillEntry(PastelVeilID)"),
                ("Necessary/CalcLoops/PostBattleCalcLoop/PostBattleCalcLoop.event", "POIN PoisonPoint"),
                ("SkillSystem/Skills/PreBattleSkills/PreBattleSkills.event", "FactionSlayer Flank Swarm"),
                ("SkillSystem/Skills/RoundsSkills/RoundsSkills.event", "AxeFaithID BlessingID"),
                ("SkillSystem/Skills/StandaloneSkills/StandaloneSkills.event", "WORD ArmsMasterID"),
                *((f"Necessary/StatGetters/{f}.event", "POIN prPlusMinus") for f in
                  ("Power", "Magic", "Skill", "Speed", "Defense", "Resistance", "Luck"))):
            with self.subTest(path=path, needle=needle):
                self.assertIn(needle, (root / path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
