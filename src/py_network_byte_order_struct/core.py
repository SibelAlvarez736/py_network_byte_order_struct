"""Read and write multi-byte integers in network byte order.

The functions here are deliberately thin wrappers around ``struct``. The point
of the module is the error contract: every unpacker raises ``BufferTooShortError``
when the buffer is too small and every packer raises ``ValueOutOfRangeError``
when the value does not fit the requested width. ``struct`` itself raises
``struct.error`` for both cases, and callers cannot tell them apart without
string matching. Splitting the two cases lets a protocol parser react
differently to a truncated frame (wait for more bytes) than to a malformed
value (drop the connection).

Network byte order is big-endian (RFC 1700). The ``!`` prefix in the struct
format strings selects big-endian with standard sizes, which is exactly the
wire format used by IP, TCP, and UDP headers.
"""

from __future__ import annotations

import struct
from typing import Final

__all__ = [
    "NetworkByteOrderError",
    "BufferTooShortError",
    "ValueOutOfRangeError",
    "pack_uint16",
    "pack_uint32",
    "pack_uint64",
    "unpack_uint16",
    "unpack_uint32",
    "unpack_uint64",
    "pack_int16",
    "pack_int32",
    "pack_int64",
    "unpack_int16",
    "unpack_int32",
    "unpack_int64",
]


class NetworkByteOrderError(ValueError):
    """Base class for errors raised by this module."""


class BufferTooShortError(NetworkByteOrderError):
    """Raised when an unpacker is given fewer bytes than the type requires."""

    def __init__(self, needed: int, got: int) -> None:
        self.needed = needed
        self.got = got
        super().__init__(f"need {needed} bytes, got {got}")


class ValueOutOfRangeError(NetworkByteOrderError):
    """Raised when a value cannot be represented in the requested width."""

    def __init__(self, value: int, width: int) -> None:
        self.value = value
        self.width = width
        super().__init__(f"value {value!r} does not fit in {width} bits")


# Pre-built Struct objects. struct.Struct.compile() is cheap but not free, and
# protocol codecs call these in tight loops.
_UINT16: Final = struct.Struct("!H")
_UINT32: Final = struct.Struct("!I")
_UINT64: Final = struct.Struct("!Q")
_INT16: Final = struct.Struct("!h")
_INT32: Final = struct.Struct("!i")
_INT64: Final = struct.Struct("!q")

_UINT16_MIN: Final = 0
_UINT16_MAX: Final = (1 << 16) - 1
_UINT32_MIN: Final = 0
_UINT32_MAX: Final = (1 << 32) - 1
_UINT64_MIN: Final = 0
_UINT64_MAX: Final = (1 << 64) - 1
_INT16_MIN: Final = -(1 << 15)
_INT16_MAX: Final = (1 << 15) - 1
_INT32_MIN: Final = -(1 << 31)
_INT32_MAX: Final = (1 << 31) - 1
_INT64_MIN: Final = -(1 << 63)
_INT64_MAX: Final = (1 << 63) - 1


def _pack(s: struct.Struct, value: int, width: int, lo: int, hi: int) -> bytes:
    # bool is a subclass of int, and packing True as 1 is a common source of
    # silent protocol bugs, so reject it explicitly.
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"value must be int, not {type(value).__name__}")
    if value < lo or value > hi:
        raise ValueOutOfRangeError(value, width)
    return s.pack(value)


def _unpack(s: struct.Struct, data: bytes, offset: int) -> int:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError(f"data must be bytes-like, not {type(data).__name__}")
    if isinstance(offset, bool) or not isinstance(offset, int):
        raise TypeError(f"offset must be int, not {type(offset).__name__}")
    if offset < 0:
        raise ValueError("offset must be non-negative")
    size = s.size
    if offset + size > len(data):
        raise BufferTooShortError(needed=size, got=max(0, len(data) - offset))
    return s.unpack_from(data, offset)[0]


def pack_uint16(value: int) -> bytes:
    """Pack an unsigned 16-bit integer as two big-endian bytes."""
    return _pack(_UINT16, value, 16, _UINT16_MIN, _UINT16_MAX)


def pack_uint32(value: int) -> bytes:
    """Pack an unsigned 32-bit integer as four big-endian bytes."""
    return _pack(_UINT32, value, 32, _UINT32_MIN, _UINT32_MAX)


def pack_uint64(value: int) -> bytes:
    """Pack an unsigned 64-bit integer as eight big-endian bytes."""
    return _pack(_UINT64, value, 64, _UINT64_MIN, _UINT64_MAX)


def pack_int16(value: int) -> bytes:
    """Pack a signed 16-bit integer as two big-endian bytes (two's complement)."""
    return _pack(_INT16, value, 16, _INT16_MIN, _INT16_MAX)


def pack_int32(value: int) -> bytes:
    """Pack a signed 32-bit integer as four big-endian bytes (two's complement)."""
    return _pack(_INT32, value, 32, _INT32_MIN, _INT32_MAX)


def pack_int64(value: int) -> bytes:
    """Pack a signed 64-bit integer as eight big-endian bytes (two's complement)."""
    return _pack(_INT64, value, 64, _INT64_MIN, _INT64_MAX)


def unpack_uint16(data: bytes, offset: int = 0) -> int:
    """Read an unsigned 16-bit big-endian integer from ``data`` at ``offset``."""
    return _unpack(_UINT16, data, offset)


def unpack_uint32(data: bytes, offset: int = 0) -> int:
    """Read an unsigned 32-bit big-endian integer from ``data`` at ``offset``."""
    return _unpack(_UINT32, data, offset)


def unpack_uint64(data: bytes, offset: int = 0) -> int:
    """Read an unsigned 64-bit big-endian integer from ``data`` at ``offset``."""
    return _unpack(_UINT64, data, offset)


def unpack_int16(data: bytes, offset: int = 0) -> int:
    """Read a signed 16-bit big-endian integer from ``data`` at ``offset``."""
    return _unpack(_INT16, data, offset)


def unpack_int32(data: bytes, offset: int = 0) -> int:
    """Read a signed 32-bit big-endian integer from ``data`` at ``offset``."""
    return _unpack(_INT32, data, offset)


def unpack_int64(data: bytes, offset: int = 0) -> int:
    """Read a signed 64-bit big-endian integer from ``data`` at ``offset``."""
    return _unpack(_INT64, data, offset)
