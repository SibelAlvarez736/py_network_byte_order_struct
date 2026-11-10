"""Tests for py_network_byte_order_struct.core.

Run with ``PYTHONPATH=src python -m unittest discover -s tests``.
"""

import struct
import unittest

from py_network_byte_order_struct import (
    BufferTooShortError,
    NetworkByteOrderError,
    ValueOutOfRangeError,
    pack_int16,
    pack_int32,
    pack_int64,
    pack_uint16,
    pack_uint32,
    pack_uint64,
    unpack_int16,
    unpack_int32,
    unpack_int64,
    unpack_uint16,
    unpack_uint32,
    unpack_uint64,
)


class TestPackUnsigned(unittest.TestCase):
    def test_uint16_known_bytes(self) -> None:
        self.assertEqual(pack_uint16(0x0102), b"\x01\x02")
        self.assertEqual(pack_uint16(0), b"\x00\x00")
        self.assertEqual(pack_uint16(0xFFFF), b"\xff\xff")

    def test_uint32_known_bytes(self) -> None:
        self.assertEqual(pack_uint32(0x01020304), b"\x01\x02\x03\x04")
        self.assertEqual(pack_uint32(0), b"\x00\x00\x00\x00")
        self.assertEqual(pack_uint32(0xFFFFFFFF), b"\xff\xff\xff\xff")

    def test_uint64_known_bytes(self) -> None:
        self.assertEqual(
            pack_uint64(0x0102030405060708),
            b"\x01\x02\x03\x04\x05\x06\x07\x08",
        )
        self.assertEqual(pack_uint64(0), b"\x00" * 8)
        self.assertEqual(pack_uint64(0xFFFFFFFFFFFFFFFF), b"\xff" * 8)

    def test_uint16_rejects_negative(self) -> None:
        with self.assertRaises(ValueOutOfRangeError) as cm:
            pack_uint16(-1)
        self.assertEqual(cm.exception.width, 16)
        self.assertEqual(cm.exception.value, -1)

    def test_uint16_rejects_overflow(self) -> None:
        with self.assertRaises(ValueOutOfRangeError):
            pack_uint16(0x10000)

    def test_uint32_rejects_overflow(self) -> None:
        with self.assertRaises(ValueOutOfRangeError):
            pack_uint32(1 << 32)

    def test_uint64_rejects_overflow(self) -> None:
        with self.assertRaises(ValueOutOfRangeError):
            pack_uint64(1 << 64)

    def test_pack_rejects_bool(self) -> None:
        # bool is an int subclass; packing True as 1 hides bugs.
        with self.assertRaises(TypeError):
            pack_uint16(True)

    def test_pack_rejects_non_int(self) -> None:
        with self.assertRaises(TypeError):
            pack_uint16(1.0)


class TestPackSigned(unittest.TestCase):
    def test_int16_known_bytes(self) -> None:
        self.assertEqual(pack_int16(0x0102), b"\x01\x02")
        self.assertEqual(pack_int16(0), b"\x00\x00")
        self.assertEqual(pack_int16(-1), b"\xff\xff")
        self.assertEqual(pack_int16(-2), b"\xff\xfe")

    def test_int32_known_bytes(self) -> None:
        self.assertEqual(pack_int32(0x01020304), b"\x01\x02\x03\x04")
        self.assertEqual(pack_int32(-1), b"\xff\xff\xff\xff")

    def test_int64_known_bytes(self) -> None:
        self.assertEqual(
            pack_int64(0x0102030405060708),
            b"\x01\x02\x03\x04\x05\x06\x07\x08",
        )
        self.assertEqual(pack_int64(-1), b"\xff" * 8)

    def test_int16_bounds(self) -> None:
        self.assertEqual(len(pack_int16(-32768)), 2)
        self.assertEqual(len(pack_int16(32767)), 2)
        with self.assertRaises(ValueOutOfRangeError):
            pack_int16(-32769)
        with self.assertRaises(ValueOutOfRangeError):
            pack_int16(32768)

    def test_int32_bounds(self) -> None:
        self.assertEqual(len(pack_int32(-(1 << 31))), 4)
        self.assertEqual(len(pack_int32((1 << 31) - 1)), 4)
        with self.assertRaises(ValueOutOfRangeError):
            pack_int32(-(1 << 31) - 1)
        with self.assertRaises(ValueOutOfRangeError):
            pack_int32(1 << 31)

    def test_int64_bounds(self) -> None:
        self.assertEqual(len(pack_int64(-(1 << 63))), 8)
        self.assertEqual(len(pack_int64((1 << 63) - 1)), 8)
        with self.assertRaises(ValueOutOfRangeError):
            pack_int64(-(1 << 63) - 1)
        with self.assertRaises(ValueOutOfRangeError):
            pack_int64(1 << 63)


class TestUnpackUnsigned(unittest.TestCase):
    def test_uint16_roundtrip(self) -> None:
        for value in (0, 1, 0x00FF, 0x0102, 0x8000, 0xFFFF):
            self.assertEqual(unpack_uint16(pack_uint16(value)), value)

    def test_uint32_roundtrip(self) -> None:
        for value in (0, 1, 0x01020304, 0x80000000, 0xFFFFFFFF):
            self.assertEqual(unpack_uint32(pack_uint32(value)), value)

    def test_uint64_roundtrip(self) -> None:
        for value in (0, 1, 0x0102030405060708, 1 << 63, 0xFFFFFFFFFFFFFFFF):
            self.assertEqual(unpack_uint64(pack_uint64(value)), value)

    def test_unpack_uint16_with_offset(self) -> None:
        data = b"\xaa\xbb\x01\x02\xcc"
        self.assertEqual(unpack_uint16(data, 2), 0x0102)

    def test_unpack_uint32_with_offset(self) -> None:
        data = b"\x00\x01\x02\x03\x04\x05"
        self.assertEqual(unpack_uint32(data, 1), 0x01020304)

    def test_unpack_uint64_with_offset(self) -> None:
        data = b"\xff" + b"\x01\x02\x03\x04\x05\x06\x07\x08"
        self.assertEqual(unpack_uint64(data, 1), 0x0102030405060708)

    def test_unpack_uint16_short(self) -> None:
        with self.assertRaises(BufferTooShortError) as cm:
            unpack_uint16(b"\x01")
        self.assertEqual(cm.exception.needed, 2)
        self.assertEqual(cm.exception.got, 1)

    def test_unpack_uint32_short(self) -> None:
        with self.assertRaises(BufferTooShortError) as cm:
            unpack_uint32(b"\x01\x02\x03")
        self.assertEqual(cm.exception.needed, 4)
        self.assertEqual(cm.exception.got, 3)

    def test_unpack_uint64_short(self) -> None:
        with self.assertRaises(BufferTooShortError):
            unpack_uint64(b"\x00" * 7)

    def test_unpack_offset_runs_off_end(self) -> None:
        with self.assertRaises(BufferTooShortError) as cm:
            unpack_uint16(b"\x00\x01", 1)
        self.assertEqual(cm.exception.needed, 2)
        self.assertEqual(cm.exception.got, 1)

    def test_unpack_negative_offset(self) -> None:
        with self.assertRaises(ValueError):
            unpack_uint16(b"\x00\x01", -1)

    def test_unpack_accepts_bytearray_and_memoryview(self) -> None:
        self.assertEqual(unpack_uint16(bytearray(b"\x01\x02")), 0x0102)
        self.assertEqual(unpack_uint16(memoryview(b"\x01\x02")), 0x0102)

    def test_unpack_rejects_str(self) -> None:
        with self.assertRaises(TypeError):
            unpack_uint16("\x01\x02")  # type: ignore[arg-type]


class TestUnpackSigned(unittest.TestCase):
    def test_int16_roundtrip(self) -> None:
        for value in (-32768, -1, 0, 1, 32767):
            self.assertEqual(unpack_int16(pack_int16(value)), value)

    def test_int32_roundtrip(self) -> None:
        for value in (-(1 << 31), -1, 0, 1, (1 << 31) - 1):
            self.assertEqual(unpack_int32(pack_int32(value)), value)

    def test_int64_roundtrip(self) -> None:
        for value in (-(1 << 63), -1, 0, 1, (1 << 63) - 1):
            self.assertEqual(unpack_int64(pack_int64(value)), value)

    def test_int16_with_offset(self) -> None:
        data = b"\xaa\xff\xfe\xbb"
        self.assertEqual(unpack_int16(data, 1), -2)

    def test_int16_short(self) -> None:
        with self.assertRaises(BufferTooShortError):
            unpack_int16(b"\x01")


class TestMatchesStructModule(unittest.TestCase):
    """Cross-check against the stdlib so the byte order is provably big-endian."""

    def test_uint16_matches_stdlib(self) -> None:
        for value in (0, 1, 0x0102, 0xFFFF):
            self.assertEqual(pack_uint16(value), struct.pack(">H", value))

    def test_uint32_matches_stdlib(self) -> None:
        for value in (0, 0x01020304, 0xFFFFFFFF):
            self.assertEqual(pack_uint32(value), struct.pack(">I", value))

    def test_uint64_matches_stdlib(self) -> None:
        for value in (0, 0x0102030405060708, 0xFFFFFFFFFFFFFFFF):
            self.assertEqual(pack_uint64(value), struct.pack(">Q", value))

    def test_int16_matches_stdlib(self) -> None:
        for value in (-32768, -1, 0, 32767):
            self.assertEqual(pack_int16(value), struct.pack(">h", value))

    def test_int32_matches_stdlib(self) -> None:
        for value in (-(1 << 31), -1, 0, (1 << 31) - 1):
            self.assertEqual(pack_int32(value), struct.pack(">i", value))

    def test_int64_matches_stdlib(self) -> None:
        for value in (-(1 << 63), -1, 0, (1 << 63) - 1):
            self.assertEqual(pack_int64(value), struct.pack(">q", value))


class TestErrorHierarchy(unittest.TestCase):
    def test_short_buffer_is_value_error(self) -> None:
        self.assertTrue(issubclass(BufferTooShortError, NetworkByteOrderError))
        self.assertTrue(issubclass(BufferTooShortError, ValueError))

    def test_out_of_range_is_value_error(self) -> None:
        self.assertTrue(issubclass(ValueOutOfRangeError, NetworkByteOrderError))
        self.assertTrue(issubclass(ValueOutOfRangeError, ValueError))

    def test_distinct_types(self) -> None:
        self.assertFalse(issubclass(BufferTooShortError, ValueOutOfRangeError))
        self.assertFalse(issubclass(ValueOutOfRangeError, BufferTooShortError))


if __name__ == "__main__":
    unittest.main()
