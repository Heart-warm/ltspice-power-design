#!/usr/bin/env python3
"""Audit LTspice schematic/netlist layout and clean handoff invariants."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")

    sample = raw[:256]
    odd_null_ratio = sample[1::2].count(0) / max(1, len(sample[1::2]))
    if odd_null_ratio > 0.3:
        return raw.decode("utf-16-le")

    for encoding in ("utf-8-sig", "gbk", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"cannot decode {path}")


def parse_symbols(text: str) -> list[tuple[str, int, int]]:
    result = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 4 and fields[0] == "SYMBOL":
            result.append((fields[1], int(fields[2]), int(fields[3])))
    return result


def parse_rectangles(text: str) -> list[tuple[str, int, int, int, int, int | None]]:
    result = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 6 and fields[0] == "RECTANGLE":
            style = int(fields[6]) if len(fields) >= 7 and fields[6].lstrip("-").isdigit() else None
            result.append((fields[1], int(fields[2]), int(fields[3]), int(fields[4]), int(fields[5]), style))
    return result


def parse_wires(text: str) -> list[tuple[int, int, int, int]]:
    result = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 5 and fields[0] == "WIRE":
            result.append(tuple(map(int, fields[1:5])))
    return result


def parse_flags(text: str) -> list[tuple[int, int, str]]:
    result = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 4 and fields[0] == "FLAG":
            result.append((int(fields[1]), int(fields[2]), fields[3]))
    return result


def parse_iopins(text: str) -> list[tuple[int, int, str]]:
    result = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 4 and fields[0] == "IOPIN":
            result.append((int(fields[1]), int(fields[2]), fields[3]))
    return result


def has_directive(text: str, name: str) -> bool:
    pattern = re.compile(rf"(?im)(?:^|\s)!?\s*\.{re.escape(name)}\b")
    return any(pattern.search(line) for line in text.splitlines())


def audit(
    asc: Path | None,
    cir: Path | None,
    profile: str | None,
    handoff: bool,
    require_input_ports: bool,
    min_ground_stem: int,
    min_wire_segment: int,
) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    data: dict = {"errors": errors, "warnings": warnings}
    texts: list[tuple[Path, str]] = []

    for path in (asc, cir):
        if path is None:
            continue
        if not path.is_file():
            errors.append(f"missing file: {path}")
            continue
        text = read_text(path)
        texts.append((path, text))
        data[path.suffix.lower().lstrip(".")] = {"path": str(path), "non_ascii": sum(ord(c) > 127 for c in text)}

        if handoff and has_directive(text, "meas"):
            errors.append(f"handoff file still contains .meas: {path}")
        if not has_directive(text, "tran"):
            errors.append(f"missing .tran directive: {path}")

    if asc is not None and asc.is_file():
        asc_text = read_text(asc)
        symbols = parse_symbols(asc_text)
        rectangles = parse_rectangles(asc_text)
        wires = parse_wires(asc_text)
        flags = parse_flags(asc_text)
        iopins = parse_iopins(asc_text)
        data["symbols"] = len(symbols)
        data["rectangles"] = len(rectangles)
        data["dashed_rectangles"] = sum(item[5] == 1 for item in rectangles)
        data["wires"] = len(wires)
        data["flags"] = len(flags)
        data["non_ground_flags"] = sum(net != "0" for _x, _y, net in flags)
        data["input_iopins"] = sum(port_type.lower() == "in" for _x, _y, port_type in iopins)

        if profile == "power_supply":
            if len(rectangles) < 3:
                errors.append("power_supply layout requires at least three graphical rectangles")
            if sum(item[5] == 1 for item in rectangles) < 3:
                errors.append("power_supply layout requires three dashed rectangles (style 1)")

            power_y = [y for name, _x, y in symbols if name.lower() != "bv"]
            control_y = [y for name, _x, y in symbols if name.lower() == "bv"]
            if power_y and control_y and min(control_y) - max(power_y) < 160:
                errors.append("control block is less than 160 coordinates below the power stage")
            if any(name.lower() == "bv" for name, _x, y in symbols) and not control_y:
                errors.append("control symbols were not parsed")

            diagonal_wires = [wire for wire in wires if wire[0] != wire[2] and wire[1] != wire[3]]
            if diagonal_wires:
                errors.append(f"power_supply layout contains diagonal wires: {diagonal_wires}")

        if min_wire_segment:
            short_wires = []
            for x1, y1, x2, y2 in wires:
                if x1 == x2 or y1 == y2:
                    length = abs(x2 - x1) + abs(y2 - y1)
                    if length < min_wire_segment:
                        short_wires.append((x1, y1, x2, y2, length))
            if short_wires:
                errors.append(
                    f"wire segments shorter than {min_wire_segment} coordinates: {short_wires}"
                )

        if require_input_ports:
            input_port_coords = {
                (x, y) for x, y, port_type in iopins if port_type.lower() == "in"
            }
            missing_ports = [
                (net, x, y) for x, y, net in flags if net != "0" and (x, y) not in input_port_coords
            ]
            if missing_ports:
                errors.append(f"non-ground FLAG entries missing same-coordinate IOPIN In: {missing_ports}")

        if min_ground_stem:
            missing_ground_stems = []
            for ground_x, ground_y, net in flags:
                if net != "0":
                    continue
                incident_wires = []
                for wire in wires:
                    x1, y1, x2, y2 = wire
                    if (x1, y1) == (ground_x, ground_y) or (x2, y2) == (ground_x, ground_y):
                        incident_wires.append(wire)
                has_stem = False
                for x1, y1, x2, y2 in incident_wires:
                    if x1 != x2 or x1 != ground_x:
                        continue
                    if (x1, y1) == (ground_x, ground_y):
                        other_y = y2
                    elif (x2, y2) == (ground_x, ground_y):
                        other_y = y1
                    else:
                        continue
                    if other_y < ground_y and ground_y - other_y >= min_ground_stem:
                        has_stem = True
                        break
                if not has_stem or len(incident_wires) != 1:
                    missing_ground_stems.append((ground_x, ground_y))
            if missing_ground_stems:
                errors.append(
                    f"ground FLAG entries missing downward stems of at least "
                    f"{min_ground_stem} coordinates: {missing_ground_stems}"
                )

        comment_text = [line for line in asc_text.splitlines() if line.startswith("TEXT ") and " !" not in line]
        if handoff and comment_text:
            warnings.append(f"handoff schematic contains {len(comment_text)} visible comment annotations")
        if data["asc"]["non_ascii"]:
            warnings.append("schematic contains non-ASCII text; visually inspect encoding")

    data["pass"] = not errors
    return data


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--asc", type=Path)
    parser.add_argument("--cir", type=Path)
    parser.add_argument("--layout-profile", choices=["power_supply"])
    parser.add_argument("--handoff", action="store_true")
    parser.add_argument("--require-input-ports", action="store_true")
    parser.add_argument("--min-ground-stem", type=int, default=0)
    parser.add_argument("--min-wire-segment", type=int, default=0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.asc is None and args.cir is None:
        parser.error("provide --asc and/or --cir")
    if args.min_ground_stem < 0 or args.min_wire_segment < 0:
        parser.error("minimum layout dimensions must be non-negative")
    result = audit(
        args.asc,
        args.cir,
        args.layout_profile,
        args.handoff,
        args.require_input_ports,
        args.min_ground_stem,
        args.min_wire_segment,
    )
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"PASS={result['pass']}")
        for message in result["errors"]:
            print(f"ERROR: {message}")
        for message in result["warnings"]:
            print(f"WARNING: {message}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
