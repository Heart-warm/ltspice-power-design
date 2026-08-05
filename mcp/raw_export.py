#!/usr/bin/env python3
"""解析 LTspice .raw 文件并导出指定节点波形（CSV 到 stdout 或文件）。"""
import struct
import sys
from pathlib import Path


def parse_raw(path: Path):
    data = path.read_bytes()
    # LTspice 24 的 header 是 UTF-16LE；旧版为 latin-1/UTF-8
    utf16 = False
    if data[:2] == b"\xff\xfe":
        utf16 = True
    elif b"\x00" in data[:200]:
        try:
            head_probe = data[:400].decode("utf-16-le")
            if "Title" in head_probe and "Variables" in head_probe:
                utf16 = True
        except UnicodeDecodeError:
            utf16 = False
    marker = b"Binary:\n"
    if utf16:
        marker = "Binary:\n".encode("utf-16-le")
    idx = data.find(marker)
    if idx < 0:
        # 尝试 0x0a 前的 Binary:
        idx = data.find(b"Binary:")
        raw_start = data.find(b"\n", idx) + 1
    else:
        # marker 已含换行（UTF-16LE 的 \n\x00 或 ASCII 的 \n），数据从 idx+len(marker) 开始
        raw_start = idx + len(marker)
    if utf16:
        header = data[:idx].decode("utf-16-le")
    else:
        header = data[:idx].decode("latin-1")
    # 解析变量
    vars_list = []
    for line in header.splitlines():
        if line.startswith("No. Variables"):
            n = int(line.split(":")[1].strip())
        elif line.startswith("\t") and len(line.strip()) > 0:
            # \t<index>\t<name>\t<type>
            parts = line.strip().split("\t")
            if len(parts) >= 3:
                vars_list.append((parts[0], parts[1], parts[2]))
    nvars = len(vars_list)
    # 数据类型
    if "float" in header:
        fmt = "f"
    elif "double" in header:
        fmt = "d"
    else:
        fmt = "f"
    size = struct.calcsize(fmt)
    # 从 raw 区读数据：每个点 nvars 个值
    body = data[raw_start:]
    values = []
    # LTspice 24 raw 格式：每点 = time double(8B) + (nvars-1) 个 float(4B)
    # 变量 0 (time) 是 double，其余变量是 float32
    point_size = 8 + (nvars - 1) * size
    npoints = len(body) // point_size
    for i in range(npoints):
        start = i * point_size
        t = struct.unpack("<d", body[start:start + 8])[0]
        rest = struct.unpack(f"<{nvars - 1}{fmt}", body[start + 8:start + point_size])
        values.append((t,) + rest)
    return header, vars_list, values


def main():
    if len(sys.argv) < 3:
        print("usage: raw_export.py <file.raw> <node1[,node2,...]> [out.csv]")
        return 2
    raw = Path(sys.argv[1])
    nodes = [n.strip() for n in sys.argv[2].split(",")]
    header, vars_list, values = parse_raw(raw)
    # 找列
    cols = []
    for node in nodes:
        found = None
        for i, (_, name, _) in enumerate(vars_list):
            if name == node:
                found = i
                break
        if found is None:
            print(f"node not found: {node}; available: {[v[1] for v in vars_list][:20]}", file=sys.stderr)
            return 1
        cols.append(found)
    out = sys.stdout
    # 输出每 100 点采样一行，避免太大
    step = max(1, len(values) // 20000)
    header_line = "time," + ",".join(nodes)
    print(header_line)
    for i in range(0, len(values), step):
        row = [str(values[i][0])] + [f"{values[i][c]:.6g}" for c in cols]
        print(",".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
