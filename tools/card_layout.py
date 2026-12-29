"""Use narrow digits in the save and load summary on SLPS-25519 rev 1.01."""
import struct
from aquarion import BASE


def changes():
    # The 60 bytes between the preceding return and the next function are padding.
    # Write digits backwards from the end of a five-byte buffer. The shift
    # counter gives two digits for missions, minutes and seconds, one for hours.
    address = 0x2710C4
    routine = (
        0x2408000A,  # li t0, 10
        0x24840004,  # addiu a0, a0, 4
        0xA0800000,  # sb zero, 0(a0)
        0x00A8001B,  # divu zero, a1, t0
        0x00002812,  # mflo a1
        0x00001010,  # mfhi v0
        0x24420030,  # addiu v0, v0, '0'
        0x2484FFFF,  # addiu a0, a0, -1
        0xA0820000,  # sb v0, 0(a0)
        0x00063042,  # srl a2, a2, 1
        0x00C54825,  # or t1, a2, a1
        0x1520FFF7,  # bnez t1, divu
        0x00000000,  # nop
        0x03E00008,  # jr ra
        0x00801021,  # move v0, a0
    )
    yield address, bytes(60), struct.pack("<15I", *routine)
    for call in (0x227EA4, 0x227F74, 0x227FA4, 0x227FE0):
        yield call, struct.pack("<I", 0x0C044024), struct.pack("<I", 0x0C000000 | (address >> 2))
        # Pass the returned pointer to strcat in its delay slot.
        yield call + 16, bytes.fromhex("6000a527"), bytes.fromhex("21284000")
    yield 0x227F64, bytes.fromhex("04000624"), bytes.fromhex("01000624")
    yield 0x41A3C8, bytes.fromhex("817500"), b" [\0"
    yield 0x41A3D0, bytes.fromhex("817600"), b"]\0\0"


def patch_summary(elf):
    for address, expected, replacement in changes():
        start = address - BASE
        end = start + len(expected)
        if elf[start:end] != expected or len(expected) != len(replacement):
            raise ValueError(f"Unexpected save summary data at {address:#x}")
        elf[start:end] = replacement
