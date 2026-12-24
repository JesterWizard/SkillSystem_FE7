"""Execute the built ROM's code for skills that used to do nothing.

Every routine is reached through the structure the game uses (hook literal,
calc loop list, stat getter list, unit menu) and run on a Unicorn ARM7 core.

Stubbed everywhere: skill lookup (SkillTester, except in the Roll12 tests) and
d100Result. So these tests prove wiring and arithmetic, not who owns a skill.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import EWRAM, IWRAM, RETURN_MAGIC, UNICORN_ERROR, Gba  # noqa: E402

D100 = 0x0802857C
TRUE_HIT = 0x080285A8
GET_EQUIPPED_WEAPON = 0x08016764
CALL_EVENT = 0x0800AF5C  # FE7 CallExecuteEvent, r0 = events
GET_UNIT = 0x08018D0C
GET_DEFENSE = 0x08018B70
GET_MOVE_COST = 0x080187D4

ACTOR = 0x0203A3F0
TARGET = 0x0203A470
STATS = 0x0203A3D8
ROUND_PTR = 0x0203A50C
ROUNDS = 0x0203F000
ACTION = 0x0203A85C
ACTIVE_UNIT = 0x03004690
CHAPTER = 0x0202BC06
TURN = 0x0202BC08
WEATHER = 0x0202BC0D

SCRATCH = EWRAM + 0x1000
ID = 200  # stand-in skill ID, so switched-off skills (all 255) stay distinct

MISS, CRIT, ATK_SKILL, DEF_SKILL = 0x2, 0x1, 0x4000, 0x8000


class Machine(Gba):
    """Gba plus a fake skill table: self.owned is a set of (unit address, id)."""

    def __init__(self, rom, syms):
        super().__init__(rom)
        self.syms = syms
        self.owned = set()
        self.proc_roll = 1
        self.stub(syms["SkillTester"], self._skill_tester)
        self.stub(D100, self._d100)

    def _skill_tester(self, gba):
        gba.set_args(1 if (gba.r0, gba.r1) in self.owned else 0)

    def _d100(self, gba):
        gba.set_args(self.proc_roll if gba.r0 else 0)

    def give(self, entry_name, unit, skill=ID, occurrence=0):
        """Set the ID literal that follows `entry_name`'s SkillTester pointer."""
        off = (self.syms[entry_name] & ~1) - 0x08000000
        pointer = struct.pack("<I", self.syms["SkillTester"] | 1)
        at = self.rom.index(pointer, off) + 4 + 4 * occurrence
        self.w32(0x08000000 + at, skill)
        if unit is not None:
            self.owned.add((unit, skill))

    def words(self, name):
        """A 0-terminated pointer list in ROM."""
        at = self.syms[name]
        out = []
        while True:
            value = self.r32(at)
            if not value:
                return out
            out.append(value & ~1)
            at += 4


class RomTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        cls.rom = built_rom.load()  # FE7_Hack.gba
        cls.syms = built_rom.symbols()

    def setUp(self):
        self.g = Machine(self.rom, self.syms)

    def entry(self, name):
        return self.syms[name] & ~1


class ProcTests(RomTest):
    ROUND = SCRATCH

    def setUp(self):
        super().setUp()
        for side in (ACTOR, TARGET):
            self.g.w8(side + 0x15, 10)  # skill: a 0% chance never rolls
            self.g.w8(side + 0x17, 10)  # defense

    def proc_list(self):
        # proc_loop.dmp is followed directly by its routine list.
        at = self.entry("ProcLoopParent") + len(
            (ROOT / "EngineHacks/Necessary/CalcLoops/BattleProcCalcLoop/ProcLoop/proc_loop.dmp").read_bytes()
        )
        out = []
        while self.g.r32(at):
            out.append(self.g.r32(at) & ~1)
            at += 4
        return out

    def run_proc(self, name, damage=0, attack=20, defense=8, flags=0):
        g = self.g
        self.assertIn(self.entry(name), self.proc_list(), f"{name} is not in the proc loop")
        g.w32(self.ROUND, flags)
        g.w32(self.ROUND + 4, 0x11223344)  # the next hit
        g.w16(STATS + 4, damage)
        g.w16(STATS + 6, attack)
        g.w16(STATS + 8, defense)
        g.set_args(ACTOR, TARGET, self.ROUND, STATS)
        g.run(self.entry(name))
        self.assertEqual(g.r32(self.ROUND + 4), 0x11223344, "wrote into the next hit")
        return struct.unpack("<h", struct.pack("<H", g.r16(STATS + 4)))[0], g.r32(self.ROUND) & 0x7FFFF

    def check_gates(self, name, unit, after, **kwargs):
        """No skill, failed roll and a miss all leave the hit alone."""
        start = kwargs.get("damage", 0)
        self.g.give(name, None)
        self.g.owned.clear()
        self.assertEqual(self.run_proc(name, **kwargs)[0], start)
        self.g.give(name, unit)
        self.g.proc_roll = 0
        self.assertEqual(self.run_proc(name, **kwargs)[0], start)
        self.g.proc_roll = 1
        self.assertEqual(self.run_proc(name, **dict(kwargs, flags=MISS))[0], start)
        self.assertEqual(self.run_proc(name, **kwargs)[0], after)

    def test_sure_shot(self):
        self.g.give("Proc_Sureshot", None)
        self.assertEqual(self.run_proc("Proc_Sureshot", damage=12)[0], 12)
        self.g.give("Proc_Sureshot", ACTOR)
        self.g.proc_roll = 0
        self.assertEqual(self.run_proc("Proc_Sureshot", damage=12)[0], 12)
        self.g.proc_roll = 1
        self.assertEqual(self.run_proc("Proc_Sureshot", damage=12)[0], 18)
        self.assertEqual(self.run_proc("Proc_Sureshot", flags=CRIT)[0], 54)
        # It also turns a miss into a hit.
        self.assertEqual(self.run_proc("Proc_Sureshot", flags=MISS), (18, ATK_SKILL))

    def test_impale(self):
        self.check_gates("Proc_Impale", ACTOR, 48, damage=12)
        self.assertEqual(self.run_proc("Proc_Impale")[1], ATK_SKILL | CRIT)

    def test_flare_needs_a_magic_weapon(self):
        for attributes, expected in ((0x1, 12), (0x2, 16), (0x40, 16)):
            with self.subTest(attributes=attributes):
                self.g.w32(ACTOR + 0x4C, attributes)
                self.g.give("Proc_Flare", ACTOR)
                self.assertEqual(self.run_proc("Proc_Flare", damage=12)[0], expected)
        self.check_gates("Proc_Flare", ACTOR, 16, damage=12)

    def test_vengeance_adds_half_the_damage_taken(self):
        self.g.w8(ACTOR + 0x72, 20)
        self.g.w8(ACTOR + 0x13, 9)
        self.check_gates("Proc_Vengeance", ACTOR, 17, damage=12)
        self.assertEqual(self.run_proc("Proc_Vengeance", damage=-4)[0], 1)
        self.assertEqual(self.run_proc("Proc_Vengeance", damage=125)[0], 127)

    def test_pavise_blocks_physical_hits_only(self):
        self.g.w32(TARGET + 0x4C, 0)
        self.check_gates("Proc_Pavise", TARGET, 0, damage=12, flags=CRIT)
        self.assertEqual(self.run_proc("Proc_Pavise", damage=12, flags=CRIT), (0, DEF_SKILL))
        self.g.w32(ACTOR + 0x4C, 0x2)
        self.assertEqual(self.run_proc("Proc_Pavise", damage=12)[0], 12)

    def test_great_shield(self):
        self.check_gates("Proc_GreatShield", TARGET, 0, damage=12)

    def test_deadeye_puts_the_target_to_sleep(self):
        g = self.g
        g.give("Proc_Deadeye", None)
        g.w8(TARGET + 0x6F, 0xFF)
        self.run_proc("Proc_Deadeye")
        self.assertEqual(g.r8(TARGET + 0x6F), 0xFF)
        g.give("Proc_Deadeye", ACTOR)
        self.run_proc("Proc_Deadeye", flags=MISS)
        self.assertEqual(g.r8(TARGET + 0x6F), 0xFF)
        self.run_proc("Proc_Deadeye")
        self.assertEqual(g.r8(TARGET + 0x6F), 0x32)

    def test_miracle_leaves_one_hp(self):
        g = self.g
        g.w8(TARGET + 0x12, 20)
        for current, damage, expected in ((11, 11, 10), (11, 30, 10), (11, 10, 10), (10, 30, 30), (20, 19, 19)):
            with self.subTest(hp=current, damage=damage):
                g.w8(TARGET + 0x13, current)
                g.give("Proc_Miracle", TARGET)
                self.assertEqual(self.run_proc("Proc_Miracle", damage=damage)[0], expected)
        g.owned.clear()
        g.w8(TARGET + 0x13, 11)
        self.assertEqual(self.run_proc("Proc_Miracle", damage=30)[0], 30)

    def loop_damage(self, inflicter, struck):
        """One hit through the whole loop, with Pavise on `struck`."""
        g = self.g
        g.owned.clear()
        g.give("Proc_Pavise", struck)
        g.stub(TRUE_HIT, lambda gba: gba.set_args(1))
        g.w32(ROUND_PTR, ROUNDS + 4)  # not the first hit
        g.w32(ROUNDS + 4, 0)
        g.w16(STATS + 6, 20)
        g.w16(STATS + 8, 8)
        g.w16(STATS + 0xA, 100)
        g.w16(STATS + 0xC, 0)
        g.set_args(inflicter)
        g.run(self.entry("ProcLoopParent"))
        return g.r16(STATS + 4)

    def test_loop_passes_the_struck_unit_to_defensive_procs(self):
        # The attacker's own hit, then the defender's counterattack.
        self.assertEqual(self.loop_damage(ACTOR, TARGET), 0)
        self.assertEqual(self.loop_damage(TARGET, ACTOR), 0)
        self.assertEqual(self.loop_damage(ACTOR, ACTOR), 12)
        self.assertEqual(self.loop_damage(TARGET, TARGET), 12)


class PostCombatTests(RomTest):
    ATTACKER, DEFENDER = 0x01, 0x81

    def setUp(self):
        super().setUp()
        g = self.g
        self.attacker = self.unit_address(self.ATTACKER)
        self.defender = self.unit_address(self.DEFENDER)
        for address, index in ((self.attacker, self.ATTACKER), (self.defender, self.DEFENDER)):
            g.w8(address + 0x0B, index)
            g.w8(address + 0x12, 30)
            g.w8(address + 0x13, 30)
        g.w8(TARGET + 0x0B, self.DEFENDER)
        g.w8(ACTION + 0x11, 2)
        for side in (ACTOR, TARGET):
            g.w16(side + 0x5A, 20)  # attack
            g.w16(side + 0x5C, 5)  # defense

    def unit_address(self, index):
        self.g.set_args(index)
        self.g.run(GET_UNIT)
        return self.g.r0

    def fight(self, holder=None, skill="PoisonStrike", target=TARGET):
        g = self.g
        g.owned.clear()
        g.give("PoisonStrike", None, ID, 0)
        g.give("PoisonStrike", None, ID + 1, 1)
        if holder is not None:
            g.owned.add((holder, ID if skill == "PoisonStrike" else ID + 1))
        for address in (self.attacker, self.defender):
            g.w8(address + 0x13, g.r8(address + 0x13) or 0)
        for name in ("PoisonStrike", "GrislyWound"):
            self.assertIn(self.entry(name), g.words("PostCombatSkills"))
            g.set_args(self.attacker, target)
            g.run(self.entry(name))
        return g.r8(self.attacker + 0x13), g.r8(self.defender + 0x13)

    def test_poison_strike_takes_a_fifth_of_max_hp(self):
        self.assertEqual(self.fight(self.attacker), (30, 24))

    def test_no_skill_no_damage(self):
        self.assertEqual(self.fight(None), (30, 30))

    def test_poison_strike_does_not_work_when_attacked(self):
        self.assertEqual(self.fight(TARGET), (30, 30))

    def test_never_kills_or_revives(self):
        for before, after in ((7, 1), (6, 1), (1, 1), (0, 0)):
            with self.subTest(hp=before):
                self.g.w8(self.defender + 0x13, before)
                self.assertEqual(self.fight(self.attacker)[1], after)

    def test_not_after_an_item_or_without_a_target(self):
        self.assertEqual(self.fight(self.attacker, target=0), (30, 30))
        self.g.w8(ACTION + 0x11, 3)
        self.assertEqual(self.fight(self.attacker), (30, 30))

    def test_grisly_wound_on_either_side(self):
        self.assertEqual(self.fight(self.attacker, "GrislyWound"), (30, 24))
        self.g.w8(self.defender + 0x13, 30)
        self.assertEqual(self.fight(TARGET, "GrislyWound"), (24, 30))


class StatTests(RomTest):
    CASES = {
        "pPowerModifiers": ("prPushSpectrumStr",),
        "pMagicModifiers": ("prPushMag", "prPushSpectrumMag"),
        "pSkillModifiers": ("prPushSpectrumSkl",),
        "pSpeedModifiers": ("prPushSpectrumSpd",),
        "pDefenseModifiers": ("prPushSpectrumDef",),
        "pResistanceModifiers": ("prPushSpectrumRes",),
        "pLuckModifiers": ("prPushLck", "prPushSpectrumLck"),
        "pMovModifiers": ("prPushMov",),
    }

    def run_push(self, name, current_hp, skilled=True):
        g = self.g
        unit = SCRATCH
        g.owned.clear()
        g.give(name, unit if skilled else None)
        g.w8(unit + 0x12, 20)
        g.w8(unit + 0x13, current_hp)
        g.set_args(10, unit)
        g.run(self.entry(name))
        self.assertEqual(g.r1, unit)
        return g.r0

    def test_push_skills_are_in_the_getters_and_boost_at_full_hp(self):
        for stat_list, names in self.CASES.items():
            for name in names:
                with self.subTest(name=name):
                    self.assertIn(self.entry(name), self.g.words(stat_list))
                    self.assertEqual(self.run_push(name, 20), 15)
                    self.assertEqual(self.run_push(name, 19), 10)
                    self.assertEqual(self.run_push(name, 20, skilled=False), 10)

    def test_whole_defense_getter_includes_push_spectrum(self):
        g = self.g
        character, klass, unit = SCRATCH + 0x100, SCRATCH + 0x200, SCRATCH
        g.w32(unit, character)
        g.w32(unit + 4, klass)
        g.w8(unit + 0x12, 20)
        g.w8(unit + 0x13, 20)
        g.w8(unit + 0x17, 6)

        def defense():
            g.set_args(unit)
            g.run(GET_DEFENSE)
            return g.r0

        g.give("prPushSpectrumDef", None)
        without = defense()
        g.give("prPushSpectrumDef", unit)
        self.assertEqual(defense(), without + 5)


class Roll12Tests(RomTest):
    """The real SkillTester; the holder has Roll12 as a learned skill."""

    UNIT, ROLL, LIST = SCRATCH, 210, (101, 102, 255, 103)

    def setUp(self):
        super().setUp()
        g = self.g
        del g.stubs[self.entry("SkillTester")]
        g.w32(self.UNIT, SCRATCH + 0x100)
        g.w32(self.UNIT + 4, SCRATCH + 0x200)
        g.w8(self.UNIT + 0x0B, 1)
        g.w8(self.UNIT + 0x32, self.ROLL)
        g.w8(self.syms["Roll12IDLink"], self.ROLL)
        for i, skill in enumerate(self.LIST + (0,)):
            g.w8(self.syms["Roll12SkillList"] + i, skill)

    def granted(self, turn, chapter=0, battle=True):
        g = self.g
        g.w16(TURN, turn)
        g.w8(CHAPTER, chapter)
        g.w16(STATS, 1 if battle else 0)
        out = []
        for skill in (101, 102, 103, 104):
            g.set_args(self.UNIT, skill)
            g.run(self.entry("SkillTester"))
            if g.r0 & 0xFF:
                out.append(skill)
        return out

    def test_one_enabled_skill_per_turn(self):
        drawn = [self.granted(turn) for turn in range(1, 7)]
        self.assertTrue(all(len(d) == 1 for d in drawn), drawn)
        self.assertEqual({d[0] for d in drawn}, {101, 102, 103})
        self.assertEqual(self.granted(3, chapter=2), self.granted(3, chapter=2))

    def test_only_in_battle_and_only_for_holders(self):
        self.assertEqual(self.granted(1, battle=False), [])
        self.g.w8(self.UNIT + 0x32, 0)
        self.g.w8(0x0202A9D4, 0)  # drop the cached skill buffer
        self.assertEqual(self.granted(1), [])


class ConcealedWeaponTests(RomTest):
    ARENA, WEAPON_ID = SCRATCH + 0x40, SCRATCH + 0x80

    def arena_weapon(self, skilled, equipped):
        g = self.g
        self.assertEqual(self.rom[0x2ED88:0x2ED8C], bytes.fromhex("004b1847"))
        entry = struct.unpack_from("<I", self.rom, 0x2ED8C)[0] & ~1
        self.assertEqual(entry, self.entry("ConcealedWeapon"))
        g.give("ConcealedWeapon", None)
        g.owned.clear()
        if skilled:
            g.owned.add((SCRATCH, ID))
        g.w32(ACTIVE_UNIT, SCRATCH)
        g.w8(self.WEAPON_ID, 1)
        g.stub(GET_EQUIPPED_WEAPON, lambda gba: gba.set_args(equipped))
        g.set_args(self.WEAPON_ID)
        from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_SP

        g.uc.reg_write(UC_ARM_REG_R4, self.ARENA)
        g.uc.reg_write(UC_ARM_REG_SP, IWRAM + 0x7F00)
        g.uc.emu_start(entry | 1, 0x0802ED90, timeout=3_000_000)
        return g.r16(self.ARENA + 0x1A)

    def test_holder_fights_with_the_equipped_weapon(self):
        equipped = 0x2D09
        vanilla = self.arena_weapon(False, equipped)
        self.assertEqual(vanilla & 0xFF, 1)
        self.assertEqual(self.arena_weapon(True, equipped), equipped)
        self.assertEqual(self.arena_weapon(True, 0), vanilla)


class DragonVeinTests(RomTest):
    UNIT, EVENT, FLAG = SCRATCH, 0x08123456, 5

    def setUp(self):
        super().setUp()
        g = self.g
        g.w32(ACTIVE_UNIT, self.UNIT)
        g.w8(self.UNIT + 0x10, 4)
        g.w8(self.UNIT + 0x11, 7)
        g.w8(CHAPTER, 2)
        g.give("DragonVeinUsability", self.UNIT, self.g.r32(self.id_literal()) or ID)
        self.events = []
        g.stub(CALL_EVENT, lambda gba: self.events.append(gba.r0))

    def id_literal(self):
        pointer = struct.pack("<I", self.syms["SkillTester"] | 1)
        off = self.entry("DragonVeinUsability") - 0x08000000
        return 0x08000000 + self.rom.index(pointer, off) + 4

    def add_tile(self):
        # The shipped list is empty; point the routine at a one-entry list.
        g = self.g
        table = SCRATCH + 0x200
        for i, value in enumerate((2, 4, 7, self.FLAG)):
            g.w8(table + i, value)
        g.w32(table + 4, self.EVENT)
        g.w8(table + 8, 0xFF)
        g.w32(self.id_literal() + 4, table)

    def usable(self):
        self.g.run(self.entry("DragonVeinUsability"))
        return self.g.r0

    def test_in_the_unit_menu(self):
        needle = struct.pack("<I", self.syms["DragonVeinUsability"] | 1)
        table = self.entry("UnitMenuTable") - 0x08000000
        entries = [self.rom[table + 36 * i : table + 36 * (i + 1)] for i in range(40)]
        self.assertTrue(any(e[12:16] == needle for e in entries))

    def test_empty_list_never_shows(self):
        self.assertEqual(self.usable(), 3)

    def test_use_once_on_a_listed_tile(self):
        self.add_tile()
        self.assertEqual(self.usable(), 1)
        self.g.run(self.entry("DragonVeinEffect"))
        self.assertEqual(self.g.r0, 0x17)
        self.assertEqual(self.events, [self.EVENT])
        self.assertEqual(self.g.r8(ACTION + 0x11), 1)
        self.assertEqual(self.usable(), 3)

    def test_wrong_tile_chapter_or_unit(self):
        self.add_tile()
        for address, value in ((self.UNIT + 0x10, 5), (self.UNIT + 0x11, 6), (CHAPTER, 3), (self.UNIT + 0x0C, 0x40)):
            with self.subTest(address=hex(address)):
                before = self.g.r8(address)
                self.g.w8(address, value)
                self.assertEqual(self.usable(), 3)
                self.g.w8(address, before)
        self.g.owned.clear()
        self.assertEqual(self.usable(), 3)


class AcrobatTests(RomTest):
    UNIT = SCRATCH
    CLASS = 0x08BE015C + 0x54 * 2

    def table(self, g, weather, state=0):
        g.w32(self.UNIT + 4, self.CLASS)
        g.w32(self.UNIT + 0x0C, state)
        g.w8(WEATHER, weather)
        g.set_args(self.UNIT)
        g.run(GET_MOVE_COST)
        return bytes(g.uc.mem_read(g.r0, 0x41))

    def test_matches_vanilla_without_the_skill_and_flattens_with_it(self):
        clean = Gba(built_rom.CLEAN.read_bytes())
        g = self.g
        for weather in range(6):
            for state in (0, 0x800):
                with self.subTest(weather=weather, state=state):
                    vanilla = self.table(clean, weather, state)
                    g.give("AcrobatCheck", None)
                    g.owned.clear()
                    self.assertEqual(self.table(g, weather, state), vanilla)
                    g.give("AcrobatCheck", self.UNIT)
                    flat = self.table(g, weather, state)
                    self.assertEqual(flat, bytes(0xFF if c == 0xFF else 1 for c in vanilla))
        self.assertIn(1, flat)
        self.assertIn(0xFF, flat)


class PassTests(RomTest):
    RESUME = 0x03003500

    def crosses(self, mover_side, other_side, skilled=False, index=None):
        """Z flag as the movement flood fill reads it on return."""
        from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_R3, UC_ARM_REG_R7, UC_ARM_REG_SP

        g = self.g
        self.assertEqual(self.rom[0x7DC:0x7E4], bytes.fromhex("00c09fe51cff2fe1"))
        entry = struct.unpack_from("<I", self.rom, 0x7E4)[0] & ~1
        mover = index if index is not None else mover_side | 1
        g.set_args(mover)
        g.run(GET_UNIT)
        unit = g.r0
        if unit:
            g.w32(unit, SCRATCH + 0x100)
        g.give("PassCheck", None)
        g.owned.clear()
        if skilled:
            g.owned.add((unit, ID))
        fill_state = SCRATCH + 0x300
        g.w8(fill_state + 0xA, mover)
        g.uc.reg_write(UC_ARM_REG_R3, fill_state)
        g.uc.reg_write(UC_ARM_REG_R7, other_side)
        g.uc.reg_write(UC_ARM_REG_SP, IWRAM + 0x7F00)
        g.uc.emu_start(entry | 1, self.RESUME, timeout=3_000_000)
        self.assertEqual(g.uc.reg_read(UC_ARM_REG_R3), fill_state)
        return bool(g.uc.reg_read(UC_ARM_REG_CPSR) & (1 << 30))

    def test_allies_are_always_crossable(self):
        self.assertTrue(self.crosses(0x00, 0x42))

    def test_enemies_block_without_the_skill(self):
        self.assertFalse(self.crosses(0x00, 0x81))
        self.assertFalse(self.crosses(0x80, 0x01))

    def test_pass_crosses_enemies(self):
        self.assertTrue(self.crosses(0x00, 0x81, skilled=True))

    def test_fill_without_a_moving_unit_stays_blocked(self):
        self.assertFalse(self.crosses(0x00, 0x81, index=0))


if __name__ == "__main__":
    unittest.main()
