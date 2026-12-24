"""No hook may overwrite a word that untouched vanilla code loads as a pointer.

A hook written a few bytes early lands on the previous function's literal pool.
The pool value becomes `ldr r3 / bx r3`, and the hook's address word sits where
the real function starts and runs as instructions.  The Shade AI hook did this
and hung the enemy phase.
"""
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "FE7_clean.gba"
HACK = ROOT / "FE7_Hack.gba"
CODE_END = 0xC0000


def _is_pointer(value):
    return 0x02000000 <= value < 0x0A000000


class LiteralPoolTests(unittest.TestCase):
    def test_no_pointer_literal_is_replaced_by_code(self):
        if not CLEAN.is_file() or not HACK.is_file():
            raise unittest.SkipTest("ROM not present")
        clean, hack = CLEAN.read_bytes(), HACK.read_bytes()
        bad = []
        for at in range(0, CODE_END, 2):
            op = struct.unpack_from("<H", clean, at)[0]
            if op & 0xF800 != 0x4800 or clean[at : at + 2] != hack[at : at + 2]:
                continue
            target = ((at + 4) & ~3) + (op & 0xFF) * 4
            old = struct.unpack_from("<I", clean, target)[0]
            new = struct.unpack_from("<I", hack, target)[0]
            if old != new and _is_pointer(old) and not _is_pointer(new):
                bad.append(f"{target:#x}: {old:#010x} -> {new:#010x} (loaded at {at:#x})")
        self.assertEqual(bad, [])

    def test_hooked_routines_do_not_resume_inside_their_own_hook(self):
        """A hook is `ldr rX / bx rX / .word`.  Resuming inside it runs the
        address word as instructions, which silently trashes a register."""
        if not CLEAN.is_file() or not HACK.is_file():
            raise unittest.SkipTest("ROM not present")
        clean, hack = CLEAN.read_bytes(), HACK.read_bytes()
        bad = []
        for at in range(0, CODE_END, 2):
            if clean[at : at + 4] == hack[at : at + 4]:
                continue
            ldr, bx = struct.unpack_from("<HH", hack, at)
            if ldr & 0xF800 != 0x4800 or bx != 0x4700 | ((ldr >> 8 & 7) << 3):
                continue
            lit = ((at + 4) & ~3) + (ldr & 0xFF) * 4
            routine = struct.unpack_from("<I", hack, lit)[0] - 0x08000000
            if not CODE_END <= routine < len(hack):
                continue
            inside = {0x08000000 + o + 1 for o in range(at + 2, lit + 4, 2)}
            start = (routine & ~3)
            for o in range(start, min(start + 0x200, len(hack) - 3), 4):
                value = struct.unpack_from("<I", hack, o)[0]
                if value in inside:
                    bad.append(f"hook {at:#x} resumes at {value:#010x}")
        self.assertEqual(sorted(set(bad)), [])


if __name__ == "__main__":
    unittest.main()
