"""Assemble Variant 1 programs into machine code."""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InstructionSpec:
    """An opcode and its operand widths in field order."""

    opcode: int
    operand_widths: tuple[int, ...]


ADDRESS_WIDTH = 13
INSTRUCTIONS = {
    "LOAD": InstructionSpec(6, (13, ADDRESS_WIDTH)),
    "READ": InstructionSpec(1, (ADDRESS_WIDTH, ADDRESS_WIDTH, 11)),
    "WRITE": InstructionSpec(0, (ADDRESS_WIDTH, ADDRESS_WIDTH)),
    "GE": InstructionSpec(3, (ADDRESS_WIDTH,) * 3),
}
FIELD_NAMES = "ABCD"
OPCODE_WIDTH = 3
BITS_PER_BYTE = 8
SPECS_BY_OPCODE = {spec.opcode: spec for spec in INSTRUCTIONS.values()}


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


def instruction_size(spec: InstructionSpec) -> int:
    """Return the number of bytes occupied by the instruction."""
    width = OPCODE_WIDTH + sum(spec.operand_widths)
    return (width + BITS_PER_BYTE - 1) // BITS_PER_BYTE


def encode_instruction(instruction: tuple[int, ...]) -> bytes:
    """Pack parsed fields from least to most significant bit."""
    opcode, *operands = instruction
    word = opcode
    offset = OPCODE_WIDTH
    spec = SPECS_BY_OPCODE[opcode]
    for operand, width in zip(operands, spec.operand_widths):
        word |= operand << offset
        offset += width
    return word.to_bytes(instruction_size(spec), byteorder="little")


def main() -> int:
    """Assemble a source file and optionally display its machine code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="input assembly file")
    parser.add_argument("output", type=Path, help="output binary path")
    parser.add_argument(
        "--test-mode", action="store_true", help="show bytes by instruction"
    )
    args = parser.parse_args()

    try:
        instructions = assemble(args.source.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        print(f"{args.source}: {exc}", file=sys.stderr)
        return 1

    bytecode = [encode_instruction(fields) for fields in instructions]
    try:
        args.output.write_bytes(b"".join(bytecode))
    except OSError as exc:
        print(f"{args.output}: {exc}", file=sys.stderr)
        return 1

    print(f"Assembled instructions: {len(bytecode)}")
    if args.test_mode:
        for instruction in bytecode:
            print(", ".join(f"0x{byte:02X}" for byte in instruction))
    return 0


if __name__ == "__main__":
    sys.exit(main())
