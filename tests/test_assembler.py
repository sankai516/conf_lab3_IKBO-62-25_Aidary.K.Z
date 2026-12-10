"""Tests for the Variant 1 assembler."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.assembler import assemble, format_fields


EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"
EXAMPLE = EXAMPLES_DIR / "specification.asm"
EXPECTED_HEX = [
    "96 12 FF 02",
    "39 11 C3 43 43",
    "70 1F 25 02",
    "2B 08 CC 61 49 00",
]


class AssemblerTest(unittest.TestCase):
    """Check specification fields and validation of source instructions."""

    def test_specification_example(self) -> None:
        """All four instructions produce the fields in the specification."""
        program = assemble(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(
            [format_fields(instruction) for instruction in program],
            [
                "(A=6, B=594, C=767)",
                "(A=1, B=551, C=963, D=538)",
                "(A=0, B=1006, C=549)",
                "(A=3, B=261, C=460, D=587)",
            ],
        )

    def test_comments_and_whitespace(self) -> None:
        """Ignore comments and accept case-insensitive mnemonics."""
        source = "; note\n\n  load\t0, 8191 ; max address\n"
        self.assertEqual(assemble(source), [(6, 0, 8191)])

    def test_machine_code_cli(self) -> None:
        """Check exact binary output and the byte display from the CLI."""
        with TemporaryDirectory() as folder:
            output = Path(folder) / "program.bin"
            command = [
                sys.executable, "-m", "src.assembler", str(EXAMPLE),
                str(output), "--test-mode",
            ]
            result = subprocess.run(
                command, capture_output=True, text=True, check=True
            )
            self.assertEqual(
                output.read_bytes(), bytes.fromhex(" ".join(EXPECTED_HEX))
            )
            expected_lines = [
                ", ".join(f"0x{byte}" for byte in row.split())
                for row in EXPECTED_HEX
            ]
            self.assertEqual(
                result.stdout.splitlines(),
                ["Assembled instructions: 4", *expected_lines],
            )

    def test_unknown_instruction(self) -> None:
        """Report the original line number of an unknown mnemonic."""
        with self.assertRaisesRegex(ValueError, "line 2: unknown instruction"):
            assemble("\nJUMP 1")

    def test_missing_operand(self) -> None:
        """Reject the wrong number of operands."""
        with self.assertRaisesRegex(ValueError, "expected 2 operands"):
            assemble("WRITE 549")

    def test_offset_out_of_range(self) -> None:
        """Check the unsigned 11-bit boundary for a READ offset."""
        self.assertEqual(assemble("READ 0, 0, 2047"), [(1, 0, 0, 2047)])
        with self.assertRaisesRegex(ValueError, "D:.*2047"):
            assemble("READ 0, 0, 2048")


if __name__ == "__main__":
    unittest.main()
