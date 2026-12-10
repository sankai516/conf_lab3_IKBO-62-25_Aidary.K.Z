"""Execute Variant 1 machine code and export memory as CSV."""

import argparse
import csv
import sys
from pathlib import Path

from src.assembler import (
    ADDRESS_WIDTH,
    INSTRUCTIONS,
    OPCODE_WIDTH,
    SPECS_BY_OPCODE,
    instruction_size,
)

MEMORY_SIZE = 1 << ADDRESS_WIDTH
OPCODE_MASK = (1 << OPCODE_WIDTH) - 1


def decode_instruction(
    memory: list[int], pc: int, program_size: int
) -> tuple[tuple[int, ...], int]:
    """Decode fields at the program counter and compute the next address."""
    opcode = memory[pc] & OPCODE_MASK
    spec = SPECS_BY_OPCODE.get(opcode)
    if spec is None:
        raise ValueError(f"unknown opcode {opcode}")
    next_pc = pc + instruction_size(spec)
    if next_pc > program_size:
        raise ValueError("truncated instruction")

    word = int.from_bytes(bytes(memory[pc:next_pc]), byteorder="little")
    fields = [opcode]
    offset = OPCODE_WIDTH
    for width in spec.operand_widths:
        fields.append((word >> offset) & ((1 << width) - 1))
        offset += width
    return tuple(fields), next_pc


def load_constant(memory: list[int], value: int, destination: int) -> None:
    """Store the immediate value in the destination cell."""
    memory[destination] = value


def read_value(
    memory: list[int], destination: int, pointer: int, offset: int
) -> None:
    """Copy the cell addressed by the stored pointer plus the offset."""
    source = memory[pointer] + offset
    if not 0 <= source < len(memory):
        raise ValueError(f"indirect address {source} is outside memory")
    memory[destination] = memory[source]


def write_value(memory: list[int], source: int, destination: int) -> None:
    """Copy a cell directly from source to destination."""
    memory[destination] = memory[source]


def compare_greater_or_equal(
    memory: list[int], left: int, destination: int, pointer: int
) -> None:
    """Compare a direct cell with an indirect cell and store 1 or 0."""
    memory[destination] = int(memory[left] >= memory[memory[pointer]])


HANDLERS = {
    INSTRUCTIONS["LOAD"].opcode: load_constant,
    INSTRUCTIONS["READ"].opcode: read_value,
    INSTRUCTIONS["WRITE"].opcode: write_value,
    INSTRUCTIONS["GE"].opcode: compare_greater_or_equal,
}


def execute(program: bytes) -> list[int]:
    """Load machine code at address zero and run it in shared memory."""
    program_size = len(program)
    if program_size > MEMORY_SIZE:
        raise ValueError("program exceeds memory capacity")

    memory = [0] * MEMORY_SIZE
    memory[:program_size] = program
    pc = 0
    while pc < program_size:
        try:
            instruction, next_pc = decode_instruction(memory, pc, program_size)
            opcode, *operands = instruction
            HANDLERS[opcode](memory, *operands)
        except ValueError as exc:
            raise ValueError(f"address {pc}: {exc}") from exc
        pc = next_pc
    return memory


def dump_memory(path: Path, memory: list[int], start: int, end: int) -> None:
    """Save an inclusive address range with a CSV header."""
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("address", "value"))
        writer.writerows(
            (address, memory[address]) for address in range(start, end + 1)
        )


def main() -> int:
    """Run a binary program and write the requested memory range."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path, help="input binary program")
    parser.add_argument("output", type=Path, help="output CSV file")
    parser.add_argument("start", type=int, help="first address to dump")
    parser.add_argument("end", type=int, help="last address to dump")
    args = parser.parse_args()
    if not 0 <= args.start <= args.end < MEMORY_SIZE:
        parser.error(f"expected 0 <= start <= end < {MEMORY_SIZE}")

    try:
        memory = execute(args.program.read_bytes())
        dump_memory(args.output, memory, args.start, args.end)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
