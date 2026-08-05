# ltspice-power-design

LTspice 电源设计闭环：**需求契约 → 先算后画 → 增量构建门控 → 仿真矩阵 → 中文报告**。

本仓库包含三部分：

| 目录 | 内容 |
|---|---|
| [`mcp/`](mcp/) | **ltspice-local**：零依赖 MCP server（7 工具），stdio 直连 LTspice 批处理仿真 |
| [`skill/`](skill/) | **ltspice-power-design**：Hermes Agent 技能（SKILL.md + 布局规范 + 审计脚本） |
| [`examples/llc_switching_400V_24V/`](examples/llc_switching_400V_24V/) | 开关级 LLC 谐振变换器示例工程（400V → 24V / 100W） |

## mcp/ — ltspice-local

零依赖 MCP server，通过 `LTspice.exe -b` 批处理模式完成仿真闭环。

**7 个工具**：`ltspice_local_status` / `validate` / `modify` / `run` / `read_log` / `inspect_netlist` / `generate_report`

- `ltspice_local_mcp.py` — MCP server 本体（JSON-RPC over stdio）
- `mcp_ltspice_client.py` — 无 MCP 宿主时的 stdio 调用客户端：`python mcp_ltspice_client.py <tool_name> '<json_args>'`
- `raw_export.py` — LTspice 24 `.raw` 波形解析导出（time 为 double(8B)，其余变量 float32；header 为 UTF-16LE 无 BOM）

### 配置（Hermes config.yaml）

```yaml
mcp_servers:
  ltspice:
    command: <venv-python>
    args: [ <path>/ltspice_local_mcp.py ]
    env:
      LTSPICE_LOCAL_WORKSPACE: <workspace-dir>
      LTSPICE_LOCAL_EXECUTABLE: <path-to>/LTspice.exe
    timeout: 300
```

## skill/ — ltspice-power-design（Hermes Agent 技能）

从需求到交付的完整闭环流程，含：

- `SKILL.md` — 流程定义：设计契约 → 模型层级 → 先算后画 → 增量门控 → 仿真矩阵 → 报告
- `references/layout-guidelines.md` — 原理图布局纪律（分区/对齐/命名/net 标签/指令区）
- `references/layout-and-handoff.md` — 交付布局 profile 与 Verification/Handoff 分离模式
- `references/schematic-visual-style.md` — 视觉规范（正交几何、IOPIN、地符号竖茎）
- `references/simulation-checklists.md` — 仿真检查清单
- `scripts/ltspice_handoff_audit.py` — 交付前静态布局审计：

```bash
python ltspice_handoff_audit.py --asc <file.asc> --layout-profile power_supply \
    --require-input-ports --min-ground-stem 32 --min-wire-segment 32 [--handoff]
```

## examples/llc_switching_400V_24V/

开关级 LLC 谐振变换器（真实 MOSFET 半桥 + 死区 + ZVS 验证）：

- **规格**：Vin=400 V，Vout=24 V，Pout=100 W，fs=100 kHz（=fr）
- **谐振**：Lr=100 µH，Cr=25.33 nF，Lm=500 µH，Np/Ns=7.95，死区 300 ns
- `llc_switching_verification.cir` / `.asc` — 带 `.meas` 的验证源
- `llc_switching_handoff.asc` — 去除 `.meas` 的交付原理图（布局审计 PASS）
- `llc_switching_lightload.cir` / `vin350.cir` / `vin450.cir` — corner 变体
- `llc_switching_design.md` / `_requirements.md` / `_report.md` — 设计契约与中文报告
- `gen_asc.py` — 原理图生成器（按符号库实测引脚坐标生成 .asc，UTF-16LE）

**仿真结果**：Vout=24.06 V（纹波 124 mV），Pout=100.5 W，Ir_rms=0.90 A，Vcr_pk=280 V；300 ns 死区下 Q1/Q2 均实现 ZVS。

## 关键工程经验（排坑）

- **.cir 首行被 LTspice 当作标题行忽略**——首行放元件会报 "does not contain a node"；首行写 `* 注释` 或留空。
- **NMOS 体二极管方向 S→D**：高边 `D1 SWN VBUS`（阳极=SWN）、低边 `D2 0 SWN`（阳极=0）；接反会导致半桥空转（SWN 恒为分压值、Vout=0）。
- **LTspice 24 raw 格式**：time 是 double(8B)，其余变量 float32，每点 = 8 + (nvars-1)×4；header UTF-16LE 无 BOM。
- **.asc 中文 TEXT 用 UTF-16LE 编码**；LTspice 24 正常读取。
- **符号旋转改变 PIN 坐标**——SW 符号 R0：A=(x,y+16) B=(x,y+96) NC+=(x−48,y+80) NC−=(x−48,y+32)。

## License

MIT
