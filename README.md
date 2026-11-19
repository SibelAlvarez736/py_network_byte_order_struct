# py_network_byte_order_struct

Read and write multi-byte integers in network byte order (big-endian) from
byte buffers, with a clean error contract.

```python
from py_network_byte_order_struct import (
    pack_uint16,
    unpack_uint16,
    pack_int32,
    unpack_int32,
    BufferTooShortError,
    ValueOutOfRangeError,
)

frame = pack_uint16(0x0102) + pack_int32(-1)
assert frame == b"\x01\x02\xff\xff\xff\xff"

port = unpack_uint16(frame, 0)
assert port == 0x0102

delta = unpack_int32(frame, 2)
assert delta == -1

try:
    unpack_uint16(b"\x01")
except BufferTooShortError as exc:
    assert (exc.needed, exc.got) == (2, 1)

try:
    pack_uint16(0x10000)
except ValueOutOfRangeError as exc:
    assert (exc.value, exc.width) == (0x10000, 16)
```

## Why this exists

`struct` already does the byte shuffling, and this library does not try to
replace it. The problem is the error contract. `struct.unpack_from` raises
`struct.error` for both "the buffer is too short" and "the format is wrong",
and `struct.pack` raises the same `struct.error` for an out-of-range value.
A protocol parser that receives a partial TCP segment wants to wait for more
bytes; one that receives a value that cannot fit a 16-bit port wants to drop
the connection. Distinguishing those cases by matching on the exception
message is brittle and locale-dependent.

So the trade-off here is one module of thin wrappers that exist mainly to
raise `BufferTooShortError` and `ValueOutOfRangeError` instead. The wrappers
are compiled once at import time (`struct.Struct`) so the per-call cost is a
single attribute lookup, and the unpackers accept `bytes`, `bytearray`, and
`memoryview` with a caller-supplied `offset` so the same buffer can be walked
field by field.

## The awkward edge

An unpacker takes an `offset`, and the check is `offset + size > len(data)`.
That means an `offset` past the end of the buffer is reported as
`BufferTooShortError` with `got == 0`, not as an `IndexError`. A negative
offset is a programming error rather than a truncated buffer, so it raises
`ValueError` instead. If you are walking a buffer, check `len(data)` yourself
before you start; do not rely on the unpacker to tell you the frame is short
by exactly one field.

`pack_*` rejects `bool` with `TypeError` even though `bool` is an `int`
subclass. Packing `True` as `1` is almost always a bug in a protocol encoder,
and the explicit rejection is cheaper to debug than the silent byte.

## API

All integers are big-endian. All packers return `bytes`. All unpackers take
`(data, offset=0)` where `data` is `bytes`, `bytearray`, or `memoryview`, and
return `int`.

- `pack_uint16(value) -> bytes` / `unpack_uint16(data, offset=0) -> int`
- `pack_uint32(value) -> bytes` / `unpack_uint32(data, offset=0) -> int`
- `pack_uint64(value) -> bytes` / `unpack_uint64(data, offset=0) -> int`
- `pack_int16(value) -> bytes` / `unpack_int16(data, offset=0) -> int`
- `pack_int32(value) -> bytes` / `unpack_int32(data, offset=0) -> int`
- `pack_int64(value) -> bytes` / `unpack_int64(data, offset=0) -> int`

Errors:

- `NetworkByteOrderError(ValueError)` — base class, never raised directly.
- `BufferTooShortError(NetworkByteOrderError)` — carries `needed` and `got`.
- `ValueOutOfRangeError(NetworkByteOrderError)` — carries `value` and `width`
  (the bit width, 16, 32, or 64).

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

