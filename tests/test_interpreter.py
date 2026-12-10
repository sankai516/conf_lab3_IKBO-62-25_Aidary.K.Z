"""Tests for unified memory and the interpreter CLI."""

import csv
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.assembler import assemble, encode_instruction
from src.interpreter import execute


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "copy.asm"
COMPARISON = EXAMPLE.with_name("compare.asm")


def machine_code(source: str) -> bytes:
    """Assemble test programs through the same encoder as the CLI."""
    return b"".join(encode_instruction(item) for item in assemble(source))


class InterpreterTest(unittest.TestCase):
    """Check execution of memory commands and input validation."""

    def test_copy_example_cli(self) -> None:
        """Generate the expected CSV from the example program."""
        with TemporaryDirectory() as folder:
            program = Path(folder) / "copy.bin"
            output = Path(folder) / "memory.csv"
            program.write_bytes(machine_code(EXAMPLE.read_text("utf-8")))
            subprocess.run(
                [
                    sys.executable, "-m", "src.interpreter", str(program),
                    str(output), "1100", "1102",
                ],
                check=True,
            )
            with output.open(encoding="utf-8", newline="") as stream:
                self.assertEqual(
                    list(csv.reader(stream)),
                    [
                        ["address", "value"],
                        ["1100", "17"],
                        ["1101", "0"],
                        ["1102", "4096"],
                    ],
                )

    def test_code_and_data_share_memory(self) -> None:
        """Read a byte of machine code through the WRITE instruction."""
        program = machine_code("LOAD 7, 1000\nWRITE 0, 1001")
        memory = execute(program)
        self.assertEqual(memory[1000], 7)
        self.assertEqual(memory[1001], program[0])

    def test_comparison_example(self) -> None:
        """Check greater, equal and less using the indirect right operand."""
        program = machine_code(COMPARISON.read_text(encoding="utf-8"))
        memory = execute(program)
        self.assertEqual(memory[1100:1103], [1, 1, 0])

    def test_vector_comparison_examples(self) -> None:
        """Check all seven output cells for each final example."""
        cases = {
            "mixed": [1, 1, 0, 1, 1, 0, 1],
            "all_ge": [1, 1, 1, 1, 1, 1, 1],
            "all_lt": [0, 0, 0, 0, 0, 0, 0],
        }
        for name, expected in cases.items():
            with self.subTest(example=name):
                source = EXAMPLE.with_name(f"vector_{name}.asm")
                program = machine_code(source.read_text(encoding="utf-8"))
                memory = execute(program)
                self.assertEqual(memory[1200:1207], expected)

    def test_truncated_instruction(self) -> None:
        """Reject a partial instruction at the end of the program."""
        with self.assertRaisesRegex(ValueError, "truncated instruction"):
            execute(machine_code("LOAD 7, 1000")[:-1])

    def test_invalid_indirect_address(self) -> None:
        """Check the effective address of READ before accessing memory."""
        program = machine_code("LOAD 8191, 900\nREAD 950, 900, 1")
        with self.assertRaisesRegex(ValueError, "address 8192"):
            execute(program)


if __name__ == "__main__":
    unittest.main()
