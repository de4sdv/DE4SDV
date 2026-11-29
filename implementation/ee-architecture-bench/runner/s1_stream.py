"""SHA-256-verified INC-DRIVING-002 S1 driving-command stream extractor.

Preserves IEEE 754 negative zero (-0.0f) printed as ``-0`` in S1
``actuationAdapter.jsonl`` so IEEE 802.3 CRC32 verification matches every
accepted command bit-for-bit.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
import zlib

RECORD_STRUCT = struct.Struct("<ffdII")
PAYLOAD_20_STRUCT = struct.Struct("<ffdI")
RECORD_SIZE = 24


@dataclass(frozen=True)
class S1CommandRecord:
    acceleration: float
    steering_angle: float
    issue_time_sim_s: float
    sequence_count: int
    check_value: int

    def pack(self) -> bytes:
        raw20 = PAYLOAD_20_STRUCT.pack(
            self.acceleration,
            self.steering_angle,
            self.issue_time_sim_s,
            self.sequence_count,
        )
        return raw20 + struct.pack("<I", self.check_value)

    def computed_crc32(self) -> int:
        raw20 = PAYLOAD_20_STRUCT.pack(
            self.acceleration,
            self.steering_angle,
            self.issue_time_sim_s,
            self.sequence_count,
        )
        return zlib.crc32(raw20) & 0xFFFFFFFF


@dataclass(frozen=True)
class ExtractedS1Stream:
    source_path: str
    source_sha256: str
    output_sha256: str
    record_count: int
    first_seq: int
    last_seq: int


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_int_preserving_neg_zero(token: str) -> int | float:
    if token == "-0":
        return -0.0
    return int(token)


def extract_s1_commands_from_jsonl(
    jsonl_path: Path,
    *,
    expected_sha256: str | None = None,
    max_count: int | None = None,
) -> tuple[list[S1CommandRecord], str]:
    """Read accepted ``in.driving_command`` entries with bit-exact CRC32 checks."""
    actual_sha = sha256_file(jsonl_path)
    if expected_sha256 is not None and actual_sha != expected_sha256:
        raise ValueError(
            f"S1 stream SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}"
        )

    records: list[S1CommandRecord] = []
    with jsonl_path.open("r", encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            obj = json.loads(stripped, parse_int=_parse_int_preserving_neg_zero)
            if obj.get("event") != "in.driving_command":
                continue
            data = obj.get("data", {})
            if data.get("verdict") != "accepted":
                continue
            rec = S1CommandRecord(
                acceleration=float(data["acceleration"]),
                steering_angle=float(data["steeringAngle"]),
                issue_time_sim_s=float(data["issueTime_sim_s"]),
                sequence_count=int(data["seq"]),
                check_value=int(data["checkValue"]),
            )
            calc_crc = rec.computed_crc32()
            if calc_crc != rec.check_value:
                raise ValueError(
                    f"CRC32 mismatch at line {lineno} seq={rec.sequence_count}: "
                    f"computed={calc_crc} recorded={rec.check_value}"
                )
            records.append(rec)
            if max_count is not None and len(records) >= max_count:
                break

    if not records:
        raise ValueError(f"No accepted in.driving_command records found in {jsonl_path}")
    return records, actual_sha


def write_binary_stream(
    jsonl_path: Path,
    output_bin_path: Path,
    *,
    expected_sha256: str | None = None,
    max_count: int | None = None,
) -> ExtractedS1Stream:
    """Extract verified S1 commands into a packed 24-byte binary file."""
    records, src_sha = extract_s1_commands_from_jsonl(
        jsonl_path, expected_sha256=expected_sha256, max_count=max_count
    )
    output_bin_path.parent.mkdir(parents=True, exist_ok=True)
    blob = b"".join(r.pack() for r in records)
    output_bin_path.write_bytes(blob)
    out_sha = hashlib.sha256(blob).hexdigest()
    return ExtractedS1Stream(
        source_path=str(jsonl_path),
        source_sha256=src_sha,
        output_sha256=out_sha,
        record_count=len(records),
        first_seq=records[0].sequence_count,
        last_seq=records[-1].sequence_count,
    )
