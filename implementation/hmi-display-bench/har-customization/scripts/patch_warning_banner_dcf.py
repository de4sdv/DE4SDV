#!/usr/bin/env python3
"""Patch upstream AOSP Display Safety DesignCompose document (`CuF1b1eAIukB6YszX6B5OZ`)
so the HAR collision-warning (`Emergency`) and warning-unavailable (`Warning`) banners
render unclipped, centered, unobstructed at top-center, and with high-visibility
safety colors (bright red for Emergency, amber for Warning) in bold white text.

Upstream AOSP 951af0fd defects fixed deterministically without Figma or framework edits:
  1. `Alert/S` inside `#driving/notification=emergency|warning` was 172 px tall with
     `ty = -35 px` and a 32 px spacer inside a 102 px clipped container, slicing off
     the top of uppercase "COLLISION WARNING".
  2. `Alert/S` used a dark charcoal variable fill (`rgb(32, 31, 31)`) with dim gray
     subtitle text instead of high-contrast emergency red / warning amber.
  3. The `Notification` instance in `#HAR-stage` sat at `y = 612` (overlapping the
     center IVI ego vehicle icon); moving it to `y = 24` places it in clear top-center
     cluster space between the speedometer and tachometer dials.

Usage:
    python3 patch_warning_banner_dcf.py <path/to/CuF1b1eAIukB6YszX6B5OZ>
    python3 patch_warning_banner_dcf.py --check <path/to/CuF1b1eAIukB6YszX6B5OZ>
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import struct
import sys
from typing import Callable

UPSTREAM_DCF_SHA256 = "467cbf1898088a3307c3894d6a7ba528ce56c7026a69a7bb2593d39046de09e1"

# High-visibility ISO-style safety banner colors (R, G, B, A).
EMERGENCY_BG_RGBA = (204, 24, 24, 255)   # #CC1818 safety red
WARNING_BG_RGBA = (194, 114, 10, 255)    # #C2720A warning amber
TITLE_FG_RGBA = (255, 255, 255, 255)     # pure white
SUBTITLE_FG_RGBA = (255, 242, 242, 255)  # warm high-contrast white

CARD_WIDTH = 571.0
CARD_HEIGHT = 94.0
CARD_INNER_WIDTH = 539.0
CARD_INNER_HEIGHT = 70.0
NOTIFICATION_TOP_Y = 24.0

EMERGENCY_KEY = b"variant:#driving/notification=emergency\x1fNotification"
WARNING_KEY = b"variant:#driving/notification=warning\x1fNotification"
COMPONENT_SET_KEY = b"component_set:Notification"
HAR_STAGE_KEY = b"name:#HAR-stage"


def _read_varint(buf: bytes, idx: int) -> tuple[int, int]:
    val = 0
    shift = 0
    while True:
        if idx >= len(buf):
            raise ValueError("truncated varint")
        b = buf[idx]
        idx += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, idx
        shift += 7


def _encode_varint(val: int) -> bytes:
    if val < 0:
        raise ValueError(f"negative varint: {val}")
    out = bytearray()
    while True:
        b = val & 0x7F
        val >>= 7
        if val:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _decode_fields(buf: bytes) -> list[tuple[int, int, bytes | int]]:
    """Decode raw protobuf wire fields preserving exact order and unknown fields."""
    i = 0
    n = len(buf)
    fields: list[tuple[int, int, bytes | int]] = []
    while i < n:
        tag, i = _read_varint(buf, i)
        fn = tag >> 3
        wt = tag & 7
        if wt == 0:
            v, i = _read_varint(buf, i)
            fields.append((fn, wt, v))
        elif wt == 1:
            fields.append((fn, wt, buf[i : i + 8]))
            i += 8
        elif wt == 2:
            ln, i = _read_varint(buf, i)
            if i + ln > n:
                raise ValueError("length-delimited field overflow")
            fields.append((fn, wt, buf[i : i + ln]))
            i += ln
        elif wt == 5:
            fields.append((fn, wt, buf[i : i + 4]))
            i += 4
        else:
            raise ValueError(f"unsupported wire type {wt}")
    return fields


def _encode_fields(fields: list[tuple[int, int, bytes | int]]) -> bytes:
    out = bytearray()
    for fn, wt, val in fields:
        out.extend(_encode_varint((fn << 3) | wt))
        if wt == 0:
            assert isinstance(val, int)
            out.extend(_encode_varint(val))
        elif wt == 2:
            assert isinstance(val, (bytes, bytearray))
            out.extend(_encode_varint(len(val)))
            out.extend(val)
        elif wt in (1, 5):
            assert isinstance(val, (bytes, bytearray))
            out.extend(val)
        else:
            raise ValueError(f"unsupported wire type {wt}")
    return bytes(out)


def _f32(val: float) -> bytes:
    return struct.pack("<f", val)


def _encode_dim_points(val: float) -> bytes:
    # DimensionProto { oneof Dimension { float points = 3; } }
    return _encode_fields([(3, 5, _f32(val))])


def _encode_size(w: float, h: float) -> bytes:
    return _encode_fields([(1, 5, _f32(w)), (2, 5, _f32(h))])


def _encode_solid_background(rgba: tuple[int, int, int, int]) -> bytes:
    """Encode dc_bundle Background::Solid(ColorOrVar::Color(Color{r,g,b,a}))."""
    r, g, b, a = rgba
    color = _encode_fields([(1, 0, r), (2, 0, g), (3, 0, b), (4, 0, a)])
    color_or_var = _encode_fields([(1, 2, color)])
    return _encode_fields([(2, 2, color_or_var)])


def _encode_font_weight(weight: float) -> bytes:
    # FontWeight { NumOrVar { float num = 1; } }
    num_or_var = _encode_fields([(1, 5, _f32(weight))])
    return _encode_fields([(1, 2, num_or_var)])


def _encode_rect_points(start: float, end: float, top: float, bottom: float) -> bytes:
    return _encode_fields([
        (1, 2, _encode_dim_points(start)),
        (2, 2, _encode_dim_points(end)),
        (3, 2, _encode_dim_points(top)),
        (4, 2, _encode_dim_points(bottom)),
    ])


def _set_transform_xy(transform_bytes: bytes, tx: float | None = None, ty: float | None = None) -> bytes:
    fields = _decode_fields(transform_bytes)
    out: list[tuple[int, int, bytes | int]] = []
    seen_x = False
    seen_y = False
    for fn, wt, val in fields:
        if fn == 13 and wt == 5 and tx is not None:
            out.append((fn, wt, _f32(tx)))
            seen_x = True
        elif fn == 14 and wt == 5 and ty is not None:
            out.append((fn, wt, _f32(ty)))
            seen_y = True
        else:
            out.append((fn, wt, val))
    if tx is not None and not seen_x:
        out.append((13, 5, _f32(tx)))
    if ty is not None and not seen_y:
        out.append((14, 5, _f32(ty)))
    return _encode_fields(out)


def _patch_style(
    style_bytes: bytes,
    *,
    layout_fn: Callable[[list[tuple[int, int, bytes | int]]], list[tuple[int, int, bytes | int]]] | None = None,
    node_fn: Callable[[list[tuple[int, int, bytes | int]]], list[tuple[int, int, bytes | int]]] | None = None,
) -> bytes:
    fields = _decode_fields(style_bytes)
    out: list[tuple[int, int, bytes | int]] = []
    for fn, wt, val in fields:
        if fn == 1 and wt == 2 and layout_fn is not None:
            assert isinstance(val, bytes)
            out.append((fn, wt, _encode_fields(layout_fn(_decode_fields(val)))))
        elif fn == 2 and wt == 2 and node_fn is not None:
            assert isinstance(val, bytes)
            out.append((fn, wt, _encode_fields(node_fn(_decode_fields(val)))))
        else:
            out.append((fn, wt, val))
    return _encode_fields(out)


def _replace_field(
    fields: list[tuple[int, int, bytes | int]],
    target_fn: int,
    new_wt: int,
    new_val: bytes | int,
    *,
    insert_if_missing: bool = False,
) -> list[tuple[int, int, bytes | int]]:
    out: list[tuple[int, int, bytes | int]] = []
    replaced = False
    for fn, wt, val in fields:
        if fn == target_fn:
            if not replaced:
                out.append((target_fn, new_wt, new_val))
                replaced = True
        else:
            out.append((fn, wt, val))
    if insert_if_missing and not replaced:
        out.append((target_fn, new_wt, new_val))
    return out


def _patch_alert_node_style(name: str, style_bytes: bytes, bg_rgba: tuple[int, int, int, int]) -> bytes:
    if name == "Alert/S":
        def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 2, 2, _encode_rect_points(16.0, 16.0, 12.0, 12.0))
            fs = _replace_field(fs, 9, 2, _encode_dim_points(CARD_HEIGHT))
            fs = _replace_field(fs, 10, 2, _encode_dim_points(CARD_WIDTH))
            fs = _replace_field(fs, 12, 2, _encode_dim_points(CARD_HEIGHT))
            fs = _replace_field(fs, 14, 2, _encode_size(CARD_WIDTH, CARD_HEIGHT))
            return fs

        def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 7, 2, _encode_solid_background(bg_rgba), insert_if_missing=True)
            fs = _replace_field(fs, 17, 2, _encode_size(CARD_WIDTH, CARD_HEIGHT))
            out = []
            for fn, wt, val in fs:
                if fn == 12 and wt == 2:
                    assert isinstance(val, bytes)
                    out.append((fn, wt, _set_transform_xy(val, tx=4.0, ty=4.0)))
                else:
                    out.append((fn, wt, val))
            return out

        return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)

    if name == "Frame 1739329249":
        def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 3, 2, _encode_fields([(1, 0, 0)]))
            fs = _replace_field(fs, 10, 2, _encode_dim_points(CARD_INNER_WIDTH))
            fs = _replace_field(fs, 12, 2, _encode_dim_points(CARD_INNER_HEIGHT))
            fs = _replace_field(fs, 14, 2, _encode_size(CARD_INNER_WIDTH, CARD_INNER_HEIGHT))
            return fs

        def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 17, 2, _encode_size(CARD_INNER_WIDTH, CARD_INNER_HEIGHT))
            out = []
            for fn, wt, val in fs:
                if fn == 12 and wt == 2:
                    assert isinstance(val, bytes)
                    out.append((fn, wt, _set_transform_xy(val, tx=16.0, ty=12.0)))
                else:
                    out.append((fn, wt, val))
            return out

        return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)

    if name == "Frame 1739329248":
        def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 2, 2, _encode_rect_points(0.0, 0.0, 0.0, 0.0))
            fs = _replace_field(fs, 3, 2, _encode_fields([(1, 0, 0)]))
            fs = _replace_field(fs, 10, 2, _encode_dim_points(CARD_INNER_WIDTH))
            fs = _replace_field(fs, 12, 2, _encode_dim_points(CARD_INNER_HEIGHT))
            fs = _replace_field(fs, 14, 2, _encode_size(CARD_INNER_WIDTH, CARD_INNER_HEIGHT))
            fs = _replace_field(fs, 20, 0, 3)  # justify_content = Center
            return fs

        def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            return _replace_field(fs, 17, 2, _encode_size(CARD_INNER_WIDTH, CARD_INNER_HEIGHT))

        return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)

    if name in ("Frame 1739329251", "Frame 1739329250"):
        def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 9, 2, _encode_dim_points(0.0))
            fs = _replace_field(fs, 10, 2, _encode_dim_points(CARD_INNER_WIDTH))
            fs = _replace_field(fs, 12, 2, _encode_dim_points(0.0))
            fs = _replace_field(fs, 14, 2, _encode_size(CARD_INNER_WIDTH, 0.0))
            return fs

        def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            return _replace_field(fs, 17, 2, _encode_size(CARD_INNER_WIDTH, 0.0))

        return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)

    if name == "Text":
        def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 10, 2, _encode_dim_points(CARD_INNER_WIDTH))
            fs = _replace_field(fs, 14, 2, _encode_size(CARD_INNER_WIDTH, 64.0))
            return fs

        def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 17, 2, _encode_size(CARD_INNER_WIDTH, 64.0))
            out = []
            for fn, wt, val in fs:
                if fn == 12 and wt == 2:
                    assert isinstance(val, bytes)
                    out.append((fn, wt, _set_transform_xy(val, tx=0.0, ty=3.0)))
                else:
                    out.append((fn, wt, val))
            return out

        return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)

    if name == "Low tire pressure":
        def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 10, 2, _encode_dim_points(CARD_INNER_WIDTH))
            fs = _replace_field(fs, 12, 2, _encode_dim_points(36.0))
            fs = _replace_field(fs, 14, 2, _encode_size(CARD_INNER_WIDTH, 36.0))
            return fs

        def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 4, 2, _encode_font_weight(700.0))
            fs = _replace_field(fs, 13, 0, 2)  # horizontal align = Center
            fs = _replace_field(fs, 17, 2, _encode_size(CARD_INNER_WIDTH, 36.0))
            fs = _replace_field(fs, 45, 2, _encode_solid_background(TITLE_FG_RGBA), insert_if_missing=True)
            return fs

        return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)

    if name == "Please check tire pressure.":
        def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 10, 2, _encode_dim_points(CARD_INNER_WIDTH))
            fs = _replace_field(fs, 12, 2, _encode_dim_points(28.0))
            fs = _replace_field(fs, 14, 2, _encode_size(CARD_INNER_WIDTH, 28.0))
            return fs

        def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 4, 2, _encode_font_weight(600.0))
            fs = _replace_field(fs, 13, 0, 2)  # horizontal align = Center
            fs = _replace_field(fs, 17, 2, _encode_size(CARD_INNER_WIDTH, 28.0))
            fs = _replace_field(fs, 45, 2, _encode_solid_background(SUBTITLE_FG_RGBA), insert_if_missing=True)
            return fs

        return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)

    if name == "Image":
        def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            fs = _replace_field(fs, 8, 2, _encode_dim_points(0.0))
            fs = _replace_field(fs, 9, 2, _encode_dim_points(0.0))
            fs = _replace_field(fs, 10, 2, _encode_dim_points(0.0))
            fs = _replace_field(fs, 12, 2, _encode_dim_points(0.0))
            fs = _replace_field(fs, 14, 2, _encode_size(0.0, 0.0))
            return fs

        def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
            return _replace_field(fs, 17, 2, _encode_size(0.0, 0.0))

        return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)

    return style_bytes


def _patch_component_overrides(comp_info_bytes: bytes, bg_rgba: tuple[int, int, int, int]) -> bytes:
    """Update ComponentInfo.overrides (f5 map entries) inside a notification variant."""
    fields = _decode_fields(comp_info_bytes)
    out: list[tuple[int, int, bytes | int]] = []
    for fn, wt, val in fields:
        if fn == 5 and wt == 2:
            assert isinstance(val, bytes)
            ov_entry = _decode_fields(val)
            ov_name = ""
            for efn, ewt, eval_ in ov_entry:
                if efn == 1 and ewt == 2:
                    assert isinstance(eval_, bytes)
                    ov_name = eval_.decode("utf-8", errors="ignore")
            if ov_name in (
                "Alert/S",
                "Frame 1739329249",
                "Frame 1739329248",
                "Frame 1739329251",
                "Frame 1739329250",
                "Text",
                "Low tire pressure",
                "Please check tire pressure.",
                "Image",
            ):
                new_entry: list[tuple[int, int, bytes | int]] = []
                for efn, ewt, eval_ in ov_entry:
                    if efn == 2 and ewt == 2:
                        assert isinstance(eval_, bytes)
                        # ComponentOverrides { ViewStyle style = 1; ... }
                        co_fields = _decode_fields(eval_)
                        new_co = []
                        for cfn, cwt, cval in co_fields:
                            if cfn == 1 and cwt == 2:
                                assert isinstance(cval, bytes)
                                new_co.append((cfn, cwt, _patch_alert_node_style(ov_name, cval, bg_rgba)))
                            else:
                                new_co.append((cfn, cwt, cval))
                        new_entry.append((efn, ewt, _encode_fields(new_co)))
                    else:
                        new_entry.append((efn, ewt, eval_))
                out.append((fn, wt, _encode_fields(new_entry)))
            else:
                out.append((fn, wt, val))
        else:
            out.append((fn, wt, val))
    return _encode_fields(out)


def _patch_notification_view(
    view_bytes: bytes,
    bg_rgba: tuple[int, int, int, int],
    stats: dict[str, int],
) -> bytes:
    fields = _decode_fields(view_bytes)
    name = ""
    for fn, wt, val in fields:
        if fn == 3 and wt == 2:
            assert isinstance(val, bytes)
            name = val.decode("utf-8", errors="ignore")
    out: list[tuple[int, int, bytes | int]] = []
    for fn, wt, val in fields:
        if fn == 4 and wt == 2 and name in ("#driving/notification=warning", "#driving/notification=emergency"):
            assert isinstance(val, bytes)
            out.append((fn, wt, _patch_component_overrides(val, bg_rgba)))
        elif fn == 8 and wt == 2 and name in (
            "Alert/S",
            "Frame 1739329249",
            "Frame 1739329248",
            "Frame 1739329251",
            "Frame 1739329250",
            "Text",
            "Low tire pressure",
            "Please check tire pressure.",
            "Image",
        ):
            assert isinstance(val, bytes)
            out.append((fn, wt, _patch_alert_node_style(name, val, bg_rgba)))
            if name == "Alert/S":
                stats["alert_cards_patched"] += 1
        elif fn == 9 and wt == 2:
            assert isinstance(val, bytes)
            # ViewData { Container container = 1; ... }
            vd_fields = _decode_fields(val)
            new_vd = []
            for vfn, vwt, vval in vd_fields:
                if vfn == 1 and vwt == 2:
                    assert isinstance(vval, bytes)
                    cont_fields = _decode_fields(vval)
                    new_cont = []
                    for cfn, cwt, cval in cont_fields:
                        if cfn == 2 and cwt == 2:
                            assert isinstance(cval, bytes)
                            new_cont.append((cfn, cwt, _patch_notification_view(cval, bg_rgba, stats)))
                        else:
                            new_cont.append((cfn, cwt, cval))
                    new_vd.append((vfn, vwt, _encode_fields(new_cont)))
                else:
                    new_vd.append((vfn, vwt, vval))
            out.append((fn, wt, _encode_fields(new_vd)))
        else:
            out.append((fn, wt, val))
    return _encode_fields(out)


def _patch_component_set_notification(view_bytes: bytes, stats: dict[str, int]) -> bytes:
    fields = _decode_fields(view_bytes)
    out: list[tuple[int, int, bytes | int]] = []
    for fn, wt, val in fields:
        if fn == 9 and wt == 2:
            assert isinstance(val, bytes)
            vd_fields = _decode_fields(val)
            new_vd = []
            for vfn, vwt, vval in vd_fields:
                if vfn == 1 and vwt == 2:
                    assert isinstance(vval, bytes)
                    cont_fields = _decode_fields(vval)
                    new_cont = []
                    for cfn, cwt, cval in cont_fields:
                        if cfn == 2 and cwt == 2:
                            assert isinstance(cval, bytes)
                            child_name = ""
                            for kfn, kwt, kval in _decode_fields(cval):
                                if kfn == 3 and kwt == 2:
                                    assert isinstance(kval, bytes)
                                    child_name = kval.decode("utf-8", errors="ignore")
                            if child_name == "#driving/notification=emergency":
                                new_cont.append((cfn, cwt, _patch_notification_view(cval, EMERGENCY_BG_RGBA, stats)))
                            elif child_name == "#driving/notification=warning":
                                new_cont.append((cfn, cwt, _patch_notification_view(cval, WARNING_BG_RGBA, stats)))
                            else:
                                new_cont.append((cfn, cwt, cval))
                        else:
                            new_cont.append((cfn, cwt, cval))
                    new_vd.append((vfn, vwt, _encode_fields(new_cont)))
                else:
                    new_vd.append((vfn, vwt, vval))
            out.append((fn, wt, _encode_fields(new_vd)))
        else:
            out.append((fn, wt, val))
    return _encode_fields(out)


def _patch_stage_notification_style(style_bytes: bytes) -> bytes:
    def mod_l(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
        new_fs = []
        for lfn, lwt, lval in fs:
            if lfn == 1 and lwt == 2:
                assert isinstance(lval, bytes)
                # DimensionRect margin/inset: f1=start(670), f3=top(612 -> 24)
                rf = _replace_field(_decode_fields(lval), 3, 2, _encode_dim_points(NOTIFICATION_TOP_Y))
                new_fs.append((lfn, lwt, _encode_fields(rf)))
            else:
                new_fs.append((lfn, lwt, lval))
        return new_fs

    def mod_n(fs: list[tuple[int, int, bytes | int]]) -> list[tuple[int, int, bytes | int]]:
        new_fs = []
        for nfn, nwt, nval in fs:
            if nfn == 12 and nwt == 2:
                assert isinstance(nval, bytes)
                new_fs.append((nfn, nwt, _set_transform_xy(nval, ty=NOTIFICATION_TOP_Y)))
            else:
                new_fs.append((nfn, nwt, nval))
        return new_fs

    return _patch_style(style_bytes, layout_fn=mod_l, node_fn=mod_n)


def _patch_har_stage_notification_pos(view_bytes: bytes, stats: dict[str, int]) -> bytes:
    """Move the `Notification` instance in `#HAR-stage` from y=612 to y=24 (top-center)."""
    fields = _decode_fields(view_bytes)
    name = ""
    for fn, wt, val in fields:
        if fn == 3 and wt == 2:
            assert isinstance(val, bytes)
            name = val.decode("utf-8", errors="ignore")
    out: list[tuple[int, int, bytes | int]] = []
    for fn, wt, val in fields:
        if fn == 4 and wt == 2 and name == "Notification":
            assert isinstance(val, bytes)
            ci_fields = _decode_fields(val)
            new_ci: list[tuple[int, int, bytes | int]] = []
            for cfn, cwt, cval in ci_fields:
                if cfn == 5 and cwt == 2:
                    assert isinstance(cval, bytes)
                    ov_entry = _decode_fields(cval)
                    ov_name = ""
                    for efn, ewt, eval_ in ov_entry:
                        if efn == 1 and ewt == 2:
                            assert isinstance(eval_, bytes)
                            ov_name = eval_.decode("utf-8", errors="ignore")
                    if ov_name == "Notification":
                        new_entry = []
                        for efn, ewt, eval_ in ov_entry:
                            if efn == 2 and ewt == 2:
                                assert isinstance(eval_, bytes)
                                co_fields = _decode_fields(eval_)
                                new_co = [
                                    (ofn, owt, _patch_stage_notification_style(oval)) if (ofn == 1 and owt == 2) else (ofn, owt, oval)
                                    for ofn, owt, oval in co_fields
                                ]
                                new_entry.append((efn, ewt, _encode_fields(new_co)))
                            else:
                                new_entry.append((efn, ewt, eval_))
                        new_ci.append((cfn, cwt, _encode_fields(new_entry)))
                    else:
                        new_ci.append((cfn, cwt, cval))
                else:
                    new_ci.append((cfn, cwt, cval))
            out.append((fn, wt, _encode_fields(new_ci)))
        elif fn == 8 and wt == 2 and name == "Notification":
            assert isinstance(val, bytes)
            out.append((fn, wt, _patch_stage_notification_style(val)))
            stats["stage_positions_patched"] += 1
        elif fn == 9 and wt == 2:
            assert isinstance(val, bytes)
            vd_fields = _decode_fields(val)
            new_vd = []
            for vfn, vwt, vval in vd_fields:
                if vfn == 1 and vwt == 2:
                    assert isinstance(vval, bytes)
                    cont_fields = _decode_fields(vval)
                    new_cont = []
                    for cfn, cwt, cval in cont_fields:
                        if cfn == 2 and cwt == 2:
                            assert isinstance(cval, bytes)
                            new_cont.append((cfn, cwt, _patch_har_stage_notification_pos(cval, stats)))
                        else:
                            new_cont.append((cfn, cwt, cval))
                    new_vd.append((vfn, vwt, _encode_fields(new_cont)))
                else:
                    new_vd.append((vfn, vwt, vval))
            out.append((fn, wt, _encode_fields(new_vd)))
        else:
            out.append((fn, wt, val))
    return _encode_fields(out)


def patch_dcf_bytes(raw: bytes) -> tuple[bytes, dict[str, int]]:
    """Patch a DesignCompose `.dcf` buffer and return `(patched_bytes, stats)`."""
    hdr_len, hdr_start = _read_varint(raw, 0)
    hdr_end = hdr_start + hdr_len
    body_len, body_start = _read_varint(raw, hdr_end)
    body_end = body_start + body_len

    header_chunk = raw[:hdr_end]
    body_bytes = raw[body_start:body_end]
    tail_chunk = raw[body_end:]

    stats = {"alert_cards_patched": 0, "stage_positions_patched": 0}
    top_fields = _decode_fields(body_bytes)
    new_top: list[tuple[int, int, bytes | int]] = []
    for fn, wt, val in top_fields:
        if fn == 1 and wt == 2:
            assert isinstance(val, bytes)
            entry = _decode_fields(val)
            key = b""
            for efn, ewt, eval_ in entry:
                if efn == 1 and ewt == 2:
                    assert isinstance(eval_, bytes)
                    key = eval_
            if key in (EMERGENCY_KEY, WARNING_KEY, COMPONENT_SET_KEY, HAR_STAGE_KEY):
                new_entry: list[tuple[int, int, bytes | int]] = []
                for efn, ewt, eval_ in entry:
                    if efn == 2 and ewt == 2:
                        assert isinstance(eval_, bytes)
                        if key == EMERGENCY_KEY:
                            new_entry.append((efn, ewt, _patch_notification_view(eval_, EMERGENCY_BG_RGBA, stats)))
                        elif key == WARNING_KEY:
                            new_entry.append((efn, ewt, _patch_notification_view(eval_, WARNING_BG_RGBA, stats)))
                        elif key == COMPONENT_SET_KEY:
                            new_entry.append((efn, ewt, _patch_component_set_notification(eval_, stats)))
                        else:
                            new_entry.append((efn, ewt, _patch_har_stage_notification_pos(eval_, stats)))
                    else:
                        new_entry.append((efn, ewt, eval_))
                new_top.append((fn, wt, _encode_fields(new_entry)))
            else:
                new_top.append((fn, wt, val))
        else:
            new_top.append((fn, wt, val))

    new_body = _encode_fields(new_top)
    out = header_chunk + _encode_varint(len(new_body)) + new_body + tail_chunk
    return out, stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Patch HAR DesignCompose warning banners (red Emergency, amber Warning, unclipped top-center).")
    ap.add_argument("dcf_path", type=pathlib.Path, help="Path to CuF1b1eAIukB6YszX6B5OZ")
    ap.add_argument("--check", action="store_true", help="Exit 0 iff dcf_path already matches patched output")
    ap.add_argument("--allow-any-upstream", action="store_true", help="Skip upstream SHA-256 check (for synthetic tests)")
    args = ap.parse_args(argv)

    raw = args.dcf_path.read_bytes()
    patched, stats = patch_dcf_bytes(raw)
    if stats["alert_cards_patched"] == 0:
        print("ERROR: no Alert/S notification cards found in DesignCompose document", file=sys.stderr)
        return 1

    if args.check:
        if raw != patched:
            print(f"STALE: {args.dcf_path} does not match patched banner layout", file=sys.stderr)
            return 1
        print(f"OK: {args.dcf_path} matches patched warning banner layout ({hashlib.sha256(raw).hexdigest()[:16]}...)")
        return 0

    src_sha = hashlib.sha256(raw).hexdigest()
    if not args.allow_any_upstream and raw != patched and src_sha != UPSTREAM_DCF_SHA256:
        print(
            f"ERROR: unexpected upstream DCF sha256 {src_sha} (expected {UPSTREAM_DCF_SHA256})",
            file=sys.stderr,
        )
        return 1

    args.dcf_path.write_bytes(patched)
    out_sha = hashlib.sha256(patched).hexdigest()
    print(
        f"PATCHED_DCF_OK: {args.dcf_path} "
        f"alert_cards={stats['alert_cards_patched']} stage_pos={stats['stage_positions_patched']} "
        f"sha256={out_sha}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
