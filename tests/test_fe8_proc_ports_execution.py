"""Execute the SolarBrace, Pickup, Pursuer and Contrary ports on a Thumb CPU."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_fe8_turn_wta_range_ports_execution import SKILLS, _code  # noqa: E402
from test_fe8_weather_stat_exp_ports_execution import Base, STOP  # noqa: E402

ACTOR, FOE, BATTLE, HIT, ITERATOR, UNIT = (
    0x0203A3F0, 0x0203A470, 0x02001000, 0x02001100, 0x0203A50C, 0x02001200)
D100, BRAVE = 0x0802857C, 0x08029128
TESTER = 0x09000001


class Proc(Base):
    def machine(self, path, words, has, roll=1, ooze=False):
        def call(lr, r0, r1):
            if lr & ~1 == D100:
                return roll
            if lr & ~1 == BRAVE:
                return 0
            if r1 == 9:
                return int(ooze)
            return int(has)

        h = self.Harness(_code(path, words), intercept_calls=call)
        h.map_page(STOP)
        h.map_page(ACTOR, 0x200)
        h.map_page(BATTLE, 0x300)
        return h

    def go(self, h, **regs):
        return h.run(STOP - 0x08000000, regs=dict(regs, lr=STOP | 1))


class SolarBraceTests(Proc):
    def drain(self, has=True, attacker=ACTOR, damage=20, miss=False, ooze=False):
        h = self.machine("ProcSkills/SolarBrace/proc_solarbrace.s", (TESTER, 7, 9), has, ooze=ooze)
        h.seed(HIT, struct.pack("<I", 2 if miss else 0))
        h.seed(BATTLE + 4, struct.pack("<h", damage))
        h.seed(FOE + 0x13, b"\x1e")
        self.go(h, r0=attacker, r1=FOE, r2=HIT, r3=BATTLE)
        return struct.unpack("<b", h.read(HIT + 3, 1))[0]

    def test_initiator_drains_a_quarter(self):
        self.assertEqual(self.drain(), 5)
        self.assertEqual(self.drain(damage=3), 0)
        self.assertEqual(self.drain(ooze=True), -5)
        self.assertEqual(self.drain(has=False), 0)
        self.assertEqual(self.drain(miss=True), 0)
        self.assertEqual(self.drain(attacker=FOE), 0)


class PickupTests(Proc):
    def state(self, has=True, roll=1, damage=20, hp=20, attacker=ACTOR, miss=False):
        h = self.machine("ProcSkills/Pickup/proc_pickup.s", (TESTER, 7), has, roll=roll)
        h.seed(HIT, struct.pack("<I", 2 if miss else 0))
        h.seed(BATTLE + 4, struct.pack("<h", damage))
        h.seed(FOE + 0x13, bytes([hp]))
        self.go(h, r0=attacker, r1=FOE, r2=HIT, r3=BATTLE)
        return h.read(FOE + 0x0D, 1)[0]

    def test_lethal_hit_drops_the_item(self):
        self.assertEqual(self.state(), 0x10)
        self.assertEqual(self.state(damage=19), 0)
        self.assertEqual(self.state(roll=0), 0)
        self.assertEqual(self.state(has=False), 0)
        self.assertEqual(self.state(miss=True), 0)
        self.assertEqual(self.state(attacker=FOE), 0)


class PursuerTests(Proc):
    def stats(self, has=True, unit=ACTOR, config=1):
        h = self.machine("PreBattleSkills/Pursuer/Pursuer.s", (TESTER, 7), has)
        h.seed(0x0203A3D8, struct.pack("<H", config))
        h.seed(unit + 0x12, b"\x28")
        h.seed(unit + 0x5A, struct.pack("<H", 20))
        h.seed(unit + 0x5E, struct.pack("<H", 10))
        self.go(h, r0=unit)
        return tuple(struct.unpack("<H", h.read(unit + o, 2))[0] for o in (0x5A, 0x5E))

    def test_initiating_bonus(self):
        self.assertEqual(self.stats(), (30, 15))
        self.assertEqual(self.stats(has=False), (20, 10))
        self.assertEqual(self.stats(unit=FOE), (20, 10))
        self.assertEqual(self.stats(config=4), (20, 10))

    def strikes(self, has=True, unit=ACTOR, attributes=0):
        h = self.machine("ProcSkills/Adept/get_battle_unit_hit_count.s",
                         (TESTER, 255, 255, 255, 7), has)
        h.seed(ITERATOR, struct.pack("<I", HIT))
        h.seed(HIT, struct.pack("<I", attributes))
        return self.go(h, r0=unit)["r0"]

    def test_extra_strike_on_first_swing_only(self):
        self.assertEqual(self.strikes(), 2)
        self.assertEqual(self.strikes(has=False), 1)
        self.assertEqual(self.strikes(attributes=4), 1)
        self.assertEqual(self.strikes(unit=FOE), 1)


class ContraryTests(Proc):
    def seal(self, current, contrary, amount=6):
        """Runs ApplyDebuff alone, with the debuff packing replaced by a word."""
        import tempfile
        from Tools.thumb_harness import CODE_BASE, Harness, assemble
        source = (SKILLS / "DebuffSkills/SealSkills/SealSkills.s").read_text(encoding="utf-8")
        body = source[source.index("ApplyDebuff:\n@r0"):]
        body = body[:body.index(".ltorg")]
        for label in ("SealDebuffIndex", "DebuffStatNumberOfBits_Link"):   # linked at ROM base
            body = body.replace("=" + label, f"=({label}+{CODE_BASE:#x})")
        text = f""".thumb
.equ SkillTester, Literals
.equ ContraryID, Literals+4
push {{lr}}
bl ApplyDebuff
pop {{r1}}
bx r1
{body}
GetUnitDebuffEntry:
ldr r0, =0x02001200
bx lr
UnpackData_Signed:
ldr r0, [r0]
bx lr
PackData_Signed:
str r3, [r0]
bx lr
.ltorg
.align
SealDebuffIndex:
.word Pointer+{CODE_BASE:#x}
Pointer:
.word Zero+{CODE_BASE:#x}
Zero:
.word 0
DebuffStatNumberOfBits_Link:
.word 7
Literals:
.word {TESTER:#x}
.word 7
"""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "seal.s"
            src.write_text(text, encoding="utf-8")
            code = assemble(src)
        self.assertTrue(code)
        h = Harness(code, intercept_calls=lambda lr, r0, r1: int(contrary))
        h.map_page(STOP)
        h.seed(UNIT, struct.pack("<i", current))
        self.go(h, r0=UNIT + 0x40, r1=amount, r2=0)
        return struct.unpack("<i", h.read(UNIT, 4))[0]

    def test_seal_boosts_a_contrary_unit(self):
        self.assertEqual(self.seal(0, False), -6)
        self.assertEqual(self.seal(0, True), 6)
        self.assertEqual(self.seal(-8, True), 6)
        self.assertEqual(self.seal(8, True), 8)
        self.assertEqual(self.seal(-8, False), -8)


if __name__ == "__main__":
    unittest.main()
