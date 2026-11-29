#!/usr/bin/env python3
"""Generate and verify DE4SDV HAR localization protobuf (`assets/default.protobuf`).

Encodes `locale_resources.Resources` (`repeated StringElement strings = 1;` where
`StringElement { string resource_name = 1; string text = 2; }`) from
`assets/upstream_default_locale.json` + `assets/locale_overrides.json` without requiring
`protoc` at runtime.

Usage:
    python3 scripts/generate_metric_locale.py          # write assets/default.protobuf
    python3 scripts/generate_metric_locale.py --check  # exit 1 if stale
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
UPSTREAM_JSON = ROOT / "assets" / "upstream_default_locale.json"
OVERRIDES_JSON = ROOT / "assets" / "locale_overrides.json"
OUT_PB = ROOT / "assets" / "default.protobuf"


def _encode_varint(value: int) -> bytes:
    if value < 0:
        raise ValueError(f"negative varint: {value}")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def _decode_varint(buf: bytes, idx: int) -> tuple[int, int]:
    res = 0
    shift = 0
    while True:
        if idx >= len(buf):
            raise ValueError("truncated varint")
        b = buf[idx]
        idx += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80):
            return res, idx
        shift += 7


def _encode_len_delimited(field_num: int, payload: bytes) -> bytes:
    tag = (field_num << 3) | 2
    return _encode_varint(tag) + _encode_varint(len(payload)) + payload


def encode_locale_protobuf(entries: list[tuple[str, str]]) -> bytes:
    """Encode ordered `(resource_name, text)` pairs into `locale_resources.Resources` bytes."""
    out = bytearray()
    for key, val in entries:
        elem = _encode_len_delimited(1, key.encode("utf-8")) + _encode_len_delimited(2, val.encode("utf-8"))
        out.extend(_encode_len_delimited(1, elem))
    return bytes(out)


def decode_locale_protobuf(buf: bytes) -> list[tuple[str, str]]:
    """Decode `locale_resources.Resources` string entries in wire order."""
    entries: list[tuple[str, str]] = []
    idx = 0
    while idx < len(buf):
        tag, idx = _decode_varint(buf, idx)
        field_num, wire_type = tag >> 3, tag & 7
        if wire_type != 2:
            raise ValueError(f"unsupported wire_type {wire_type} at {idx}")
        length, idx = _decode_varint(buf, idx)
        chunk = buf[idx : idx + length]
        if len(chunk) != length:
            raise ValueError("truncated length-delimited field")
        idx += length
        if field_num == 1:
            j = 0
            key = ""
            val = ""
            while j < len(chunk):
                t2, j = _decode_varint(chunk, j)
                f2, w2 = t2 >> 3, t2 & 7
                if w2 != 2:
                    raise ValueError(f"unexpected inner wire_type {w2}")
                l2, j = _decode_varint(chunk, j)
                s = chunk[j : j + l2].decode("utf-8")
                j += l2
                if f2 == 1:
                    key = s
                elif f2 == 2:
                    val = s
            entries.append((key, val))
    return entries


def build_entries() -> list[tuple[str, str]]:
    base: list[list[str]] = json.loads(UPSTREAM_JSON.read_text(encoding="utf-8"))["entries"]
    overrides: dict[str, str] = json.loads(OVERRIDES_JSON.read_text(encoding="utf-8"))["overrides"]
    result: list[tuple[str, str]] = []
    seen: set[str] = set()
    for key, val in base:
        result.append((key, overrides.get(key, val)))
        seen.add(key)
    for key, val in overrides.items():
        if key not in seen:
            result.append((key, val))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate DE4SDV HAR metric/warning default.protobuf")
    parser.add_argument("--check", action="store_true", help="Exit 1 if committed default.protobuf is stale")
    args = parser.parse_args(argv)
    rendered = encode_locale_protobuf(build_entries())
    if args.check:
        if not OUT_PB.is_file() or OUT_PB.read_bytes() != rendered:
            print(f"ERROR: {OUT_PB} is stale; run python3 scripts/generate_metric_locale.py", file=sys.stderr)
            return 1
        return 0
    OUT_PB.write_bytes(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
