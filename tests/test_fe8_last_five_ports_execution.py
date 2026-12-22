"""Execute Pathfinder, GoddessDance/Stride, Detonate and ConcealedWeapon."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_fe8_turn_wta_range_ports_execution import SKILLS, _code  # noqa: E402
from test_fe8_weather_stat_exp_ports_execution import Base, STOP  # noqa: E402

GET_UNIT, GET_MOV, FLAG = 0x08018D0C, 0x08018B44, 0x080798F8
MAKE_ITEM, EQUIPPED, RALLY = 0x08016174, 0x08016764, 0
ACTION, ACTIVE, PTR, UNITS, CHAR = 0x0203A85C, 0x03004690, 0x02000000, 0x02001000, 0x02003000
BATTLE, MARKER, ACTOR, ARENA = 0x0203A3D8, 0x0203F101, 0x0203A3F0, 0x0203A7F4
TESTER = 0x09000001


def u(dep):
    return UNITS + 0x48 * dep


class Field(Base):
    def units(self, h, placed):
        """placed: {deployment id: (x, y, state)}."""
        h.map_page(STOP)
        h.map_page(UNITS, 0x2000)
        for dep, (x, y, state) in placed.items():
            h.seed(u(dep), struct.pack("<I", CHAR))
            h.seed(u(dep) + 0x0B, bytes([dep]))
            h.seed(u(dep) + 0x0C, struct.pack("<I", state))
            h.seed(u(dep) + 0x10, bytes([x, y]))
            h.seed(u(dep) + 0x13, b"\x14")

    def state(self, h, dep):
        return struct.unpack("<I", h.read(u(dep) + 0x0C, 4))[0]

    def go(self, h, entry=0, **regs):
        return h.run(STOP - 0x08000000, regs=dict(regs, lr=STOP | 1), entry_offset=entry)


class PathfinderTests(Field):
    def pending(self, ally_x=4, holder=True, action=2, moved=2, actor=1):
        placed = {actor: (1, 1, 0), 2: (ally_x, 1, 0)}

        def call(lr, r0, r1):
            target = lr & ~1
            if target == GET_UNIT:
                return u(r0) if r0 in placed else 0
            if target == GET_MOV:
                return 5
            if target == FLAG:
                return 0
            return int(holder and r0 == u(2))

        h = self.Harness(_code("PostBattleSkills/Pathfinder/Pathfinder.s", (TESTER, 7)),
                         intercept_calls=call)
        self.units(h, placed)
        h.seed(ACTION + 0x0C, bytes([actor]))
        h.seed(ACTION + 0x10, bytes([moved, action]))
        self.go(h, r0=u(actor))
        return self.state(h, actor) & 0x8000

    def test_grants_canto_near_a_holder(self):
        self.assertEqual(self.pending(), 0x8000)
        self.assertEqual(self.pending(ally_x=5), 0, "four tiles away")
        self.assertEqual(self.pending(holder=False), 0)
        self.assertEqual(self.pending(action=1), 0, "wait")
        self.assertEqual(self.pending(moved=5), 0, "no movement left")


class SquadTests(Field):
    def build(self, placed, skills=(1, 2)):
        source = SKILLS / "UnitMenuSkills/SquadCommands/SquadCommands.s"
        inc = (SKILLS / "UnitMenuSkills/HeroesMoveFE7.inc").read_text(encoding="utf-8")
        text = source.read_text(encoding="utf-8").replace('.include "../HeroesMoveFE7.inc"', inc)
        # local symbols only, so the unlinked object keeps section-relative branches
        text = "\n".join(l for l in text.splitlines() if not l.startswith((".global", ".type")))
        text = text.replace("=SquadLinks", "=(SquadLinks+0x08000000)")     # linked at ROM base
        text += f"\n.word {TESTER:#x}, 1, 2\n"
        self.rallied = []

        def call(lr, r0, r1):
            target = lr & ~1
            if target == GET_UNIT:
                return u(r0) if r0 in placed else 0
            if target == (TESTER & ~1):
                return int(r1 in skills)
            if target == RALLY:
                self.rallied.append(((r0 - UNITS) // 0x48, r1))
            return 0

        from Tools.thumb_harness import assemble, symbol_offsets
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "squad.s"
            src.write_text(text, encoding="utf-8")
            code, self.off = assemble(src), symbol_offsets(src)
        h = self.Harness(code, intercept_calls=call)
        self.units(h, placed)
        h.seed(PTR, bytes(4))
        h.seed(ACTIVE, struct.pack("<I", u(1)))
        h.seed(ACTION, bytes(0x20))
        return h

    PLACED = {1: (5, 5, 0), 2: (5, 6, 0x42), 3: (7, 5, 0x42), 4: (9, 5, 0), 0x81: (4, 5, 2)}

    def usable(self, name, placed, **kw):
        h = self.build(placed, **kw)
        return self.go(h, self.off[name])["r0"]

    def test_dance_needs_a_grayed_adjacent_ally(self):
        self.assertEqual(self.usable("GoddessDanceUsability", self.PLACED), 1)
        self.assertEqual(self.usable("GoddessDanceUsability", self.PLACED, skills=()), 3)
        self.assertEqual(self.usable("GoddessDanceUsability",
                                     {1: (5, 5, 0), 2: (5, 6, 0), 0x81: (4, 5, 2)}), 3)
        self.assertEqual(self.usable("GoddessDanceUsability", {**self.PLACED, 1: (5, 5, 0x40)}), 3)

    def test_stride_needs_an_ally_within_three(self):
        self.assertEqual(self.usable("StrideUsability", self.PLACED), 1)
        self.assertEqual(self.usable("StrideUsability", {1: (5, 5, 0), 4: (9, 5, 0)}), 3)

    def test_picking_a_command_sets_the_action(self):
        for name, kind in (("GoddessDanceEffect", 1), ("StrideEffect", 2)):
            h = self.build(self.PLACED)
            self.assertEqual(self.go(h, self.off[name])["r0"], 0x17)
            self.assertEqual(h.read(ACTION + 0x11, 1)[0], 0x1F)
            self.assertEqual(h.read(ACTION + 0x0D, 1)[0], kind)

    def act(self, kind):
        h = self.build(self.PLACED)
        h.seed(ACTION + 0x0D, bytes([kind]))
        self.go(h, self.off["SquadDoAction"])
        return h

    def test_dance_refreshes_adjacent_allies_only(self):
        h = self.act(1)
        self.assertEqual(self.state(h, 2), 0)
        self.assertEqual(self.state(h, 3), 0x42, "two tiles away")
        self.assertEqual(self.state(h, 0x81), 2, "foe")
        self.assertEqual(self.state(h, 1), 0x40)
        self.assertEqual(self.rallied, [])

    def test_stride_rallies_movement_within_three(self):
        h = self.act(2)
        self.assertEqual(self.rallied, [(2, 0x40), (3, 0x40)])
        self.assertEqual(self.state(h, 2), 0x42, "Stride does not refresh")


class DetonateTests(Field):
    def battle(self, has=True, marker=17, dep=1, config=1, uses=30, unit=ACTOR):
        h = self.Harness(_code("PreBattleSkills/Detonate/Detonate.s", (TESTER, 7)),
                         intercept_calls=lambda lr, r0, r1: int(has))
        h.map_page(STOP)
        h.map_page(ACTOR, 0x200)
        h.seed(MARKER, bytes([marker]))
        h.seed(BATTLE, struct.pack("<H", config))
        h.seed(unit + 0x0B, bytes([dep]))
        h.seed(unit + 0x48, struct.pack("<H", uses << 8 | 5))
        h.seed(unit + 0x4A, struct.pack("<H", uses << 8 | 5))
        h.seed(unit + 0x5A, struct.pack("<H", 12))
        self.go(h, r0=unit)
        return tuple(struct.unpack("<H", h.read(unit + o, 2))[0] for o in (0x5A, 0x48))

    def test_uses_become_attack(self):
        self.assertEqual(self.battle(), (30, 0x0105))
        self.assertEqual(self.battle(config=2), (30, 0x1E05), "forecast keeps the weapon")
        for kw in (dict(has=False), dict(marker=3), dict(dep=0x81), dict(unit=0x0203A470)):
            with self.subTest(**kw):
                self.assertEqual(self.battle(**kw), (12, 0x1E05))
        self.assertEqual(self.battle(uses=0xFF), (12, 0xFF05))


class ConcealedWeaponTests(Field):
    def weapon(self, has=True, equipped=0x2D05):
        def call(lr, r0, r1):
            target = lr & ~1
            if target == MAKE_ITEM:
                return 0x1400 | r0
            if target == EQUIPPED:
                return equipped
            return int(has)

        # The harness only spots a call four halfwords in, so pad the entry by two.
        code = bytes.fromhex("c046c046") + _code(
            "StandaloneSkills/ConcealedWeapon/ConcealedWeapon.s", (TESTER, 7))
        h = self.Harness(code, intercept_calls=call)
        h.map_page(0x0802ED90)
        h.seed(PTR, b"\x09")
        h.seed(ARENA, bytes(0x20))
        h.seed(ACTIVE, struct.pack("<I", UNITS))
        h.run(0x2ED90, regs={"r0": PTR, "r4": ARENA})
        return struct.unpack("<H", h.read(ARENA + 0x1A, 2))[0]

    def test_brings_the_equipped_weapon(self):
        self.assertEqual(self.weapon(), 0x2D05)
        self.assertEqual(self.weapon(has=False), 0x1409)
        self.assertEqual(self.weapon(equipped=0), 0x1409)


class HookTests(unittest.TestCase):
    def test_clean_rom_bytes_under_the_new_hooks(self):
        path = ROOT / "FE7_clean.gba"
        if not path.exists():
            raise unittest.SkipTest("FE7_clean.gba missing")
        rom = path.read_bytes()
        # ldrb r0,[r0] ; bl MakeNewItem ; strh r0,[r4,#0x1A]
        self.assertEqual(rom[0x2ED88:0x2ED8A], bytes.fromhex("0078"))
        self.assertEqual(rom[0x2ED8E:0x2ED90], bytes.fromhex("6083"))
        # PlayerPhase's action 0x1F slot, still the default "cancel" target
        self.assertEqual(struct.unpack_from("<I", rom, 0x1CAFC)[0], 0x0801CB4C)


if __name__ == "__main__":
    unittest.main()
