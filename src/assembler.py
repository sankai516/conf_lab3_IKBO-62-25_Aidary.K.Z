"""Translate Variant 1 assembly into instruction fields."""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InstructionSpec:
    """An opcode and its operand widths in field order."""

    opcode: int
    operand_widths: tuple[int, ...]


INSTRUCTIONS = {
    "LOAD": InstructionSpec(6, (13, 13)),
    "READ": InstructionSpec(1, (13, 13, 11)),
    "WRITE": InstructionSpec(0, (13, 13)),
    "GE": InstructionSpec(3, (13, 13, 13)),
}
FIELD_NAMES = "ABCD"


def parse_operand(token: str, width: int, field: str) -> int:
    """Read a decimal operand and validate its unsigned field width."""
    limit = (1 << width) - 1
    try:
        value = int(token, 10)
    except ValueError as exc:
        raise ValueError(f"{field}: expected a decimal integer") from exc
    if not 0 <= value <= limit:
        raise ValueError(f"{field}: expected a value from 0 to {limit}")
    return value


def parse_instruction(text: str) -> tuple[int, ...]:
    """Parse one instruction into its fields A, B, C and, if present, D."""
    mnemonic, *operand_text = text.split(maxsplit=1)
    spec = INSTRUCTIONS.get(mnemonic.upper())
    if spec is None:
        raise ValueError(f"unknown instruction {mnemonic!r}")

    operands = operand_text[0].split(",") if operand_text else []
    if len(operands) != len(spec.operand_widths):
        raise ValueError(
            f"{mnemonic}: expected {len(spec.operand_widths)} operands"
        )

    values = tuple(
        parse_operand(token, width, field)
        for token, width, field in zip(
            operands, spec.operand_widths, FIELD_NAMES[1:]
        )
    )
    return (spec.opcode, *values)


def assemble(source: str) -> list[tuple[int, ...]]:
    """Parse an assembly program, retaining source line numbers for errors."""
    program = []
    for line_number, raw_line in enumerate(source.splitlines(), start=1):
        text = raw_line.partition(";")[0].strip()
        if not text:
            continue
        try:
            program.append(parse_instruction(text))
        except ValueError as exc:
            raise ValueError(f"line {line_number}: {exc}") from exc
    return program


def format_fields(instruction: tuple[int, ...]) -> str:
    """Format the fields in the notation used by the assignment."""
    fields = ", ".join(
        f"{name}={value}" for name, value in zip(FIELD_NAMES, instruction)
    )
    return f"({fields})"


def main() -> int:
    """Run the Stage 1 assembler CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="input assembly file")
    parser.add_argument("output", type=Path, help="binary path (Stage 2)")
    parser.add_argument(
        "--test-mode", action="store_true", help="show fields"
    )
    args = parser.parse_args()

    try:
        program = assemble(args.source.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        print(f"{args.source}: {exc}", file=sys.stderr)
        return 1

    if args.test_mode:
        for instruction in program:
            print(format_fields(instruction))
    return 0


if __name__ == "__main__":
    sys.exit(main())
