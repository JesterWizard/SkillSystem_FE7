"""Chapter-event helpers: rescue, convoy, traps and memory writes.

Assembles one use of each macro onto a copy of the built ROM, as a chapter
would, and runs it.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import built_rom  # noqa: E402
from tests.gba_machine import UNICORN_ERROR, Gba  # noqa: E402

TOOLS = ROOT / "EngineHacks/QualityOfLife/EventTools/EventTools.event"
ASSEMBLER = ROOT / "EventAssembler" / ("ColorzCore.exe" if os.name == "nt" else "ColorzCore")
BASE = 0x1F00000
MAP_UNIT, GET_UNIT, UNIT_RESCUE = 0x0202E3DC, 0x08018D0C, 0x08017DE4
CREATE_ITEM, ADD_TO_CONVOY = 0x08016174, 0x0802E790
TRAPS = 0x0203A518
REFRESH = (0x08019ABC, 0x08025724)
TARGET = 0x02030000

# each use takes 16 bytes, so their addresses are BASE + 16 * n
SNIPPET = """#define EVENT_TOOLS
#include "{tools}"
ORG {base}
RescueUnits(3,4, 5,6)
GiveToConvoy(Items)
AddTraps(Traps)
SetByte({target}, 0x12345678)
SetShort({target}, 0x12345678)
SetWord({target}, 0x12345678)
Items:
BYTE 7 9 0
ALIGN 4
Traps:
BYTE 4 2 3 0 5 6 0
"""


class EventToolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if UNICORN_ERROR:
            raise unittest.SkipTest(UNICORN_ERROR)
        if not ASSEMBLER.exists():
            raise unittest.SkipTest("ColorzCore missing")
        hack = built_rom.load()  # FE7_Hack.gba
        with tempfile.TemporaryDirectory() as folder:
            rom, event = Path(folder, "rom.gba"), Path(folder, "use.event")
            rom.write_bytes(hack.ljust(BASE + 0x1000, b"\0"))
            # the include path is relative to the event file
            tools = os.path.relpath(TOOLS, folder).replace("\\", "/")
            event.write_text(SNIPPET.format(tools=tools, base=BASE, target=TARGET))
            done = subprocess.run(
                [str(ASSEMBLER), "A", "FE7", f"-output:{rom}", f"-input:{event}"],
                cwd=ASSEMBLER.parent, capture_output=True, text=True,
                env={**os.environ, "DOTNET_ROLL_FORWARD": "Major"})
            cls.rom = rom.read_bytes()
            if "No errors" not in done.stdout + done.stderr:
                raise AssertionError(done.stdout + done.stderr)

    def run_use(self, number, g=None):
        g = g or Gba(self.rom)
        g.run(0x08000000 + BASE + 16 * number)
        return g

    def map_with(self, units):
        g = Gba(self.rom)
        table = TARGET + 0x1000
        g.w32(MAP_UNIT, table)
        for y in range(10):
            g.w32(table + 4 * y, table + 0x100 + 16 * y)
        for (x, y), unit in units.items():
            g.w8(table + 0x100 + 16 * y + x, unit)
        calls = []
        from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1

        def get_unit(gba):
            uid = gba.uc.reg_read(UC_ARM_REG_R0)
            gba.uc.reg_write(UC_ARM_REG_R0, 0x0202BD00 + uid)

        g.stub(GET_UNIT, get_unit)
        g.stub(UNIT_RESCUE, lambda gba: calls.append(
            (gba.uc.reg_read(UC_ARM_REG_R0), gba.uc.reg_read(UC_ARM_REG_R1))))
        for address in REFRESH:
            g.stub(address)
        return g, calls

    def test_rescue_picks_up_the_second_unit(self):
        g, calls = self.map_with({(3, 4): 1, (5, 6): 2})
        self.run_use(0, g)
        self.assertEqual(calls, [(0x0202BD01, 0x0202BD02)])

    def test_rescue_needs_both_units(self):
        for units in ({}, {(3, 4): 1}, {(5, 6): 2}):
            g, calls = self.map_with(units)
            self.run_use(0, g)
            self.assertEqual(calls, [], units)

    def test_convoy_gets_every_listed_item(self):
        from unicorn.arm_const import UC_ARM_REG_R0
        g = Gba(self.rom)
        added = []
        g.stub(CREATE_ITEM, lambda gba: gba.uc.reg_write(
            UC_ARM_REG_R0, gba.uc.reg_read(UC_ARM_REG_R0) | 0x500))
        g.stub(ADD_TO_CONVOY, lambda gba: added.append(gba.uc.reg_read(UC_ARM_REG_R0)))
        self.run_use(1, g)
        self.assertEqual(added, [0x507, 0x509])

    def test_traps_from_the_list_are_placed(self):
        g = Gba(self.rom)
        self.run_use(2, g)
        traps = [tuple(g.r8(TRAPS + 8 * n + i) for i in range(6)) for n in range(2)]
        # x, y, kind, damage, then the two timers
        self.assertEqual(traps[0][:3], (2, 3, 4))
        self.assertEqual(traps[0][4:], (5, 6))
        self.assertEqual(traps[1][2], 0)  # nothing from the chapter's own list

    def test_memory_writes_use_their_width(self):
        for number, want in ((3, 0xFFFFFF78), (4, 0xFFFF5678), (5, 0x12345678)):
            g = Gba(self.rom)
            g.w32(TARGET, 0xFFFFFFFF)
            self.run_use(number, g)
            self.assertEqual(g.r32(TARGET), want)


if __name__ == "__main__":
    unittest.main()
