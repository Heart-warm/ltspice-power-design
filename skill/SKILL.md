---
name: ltspice-power-design
description: "LTspice 电源设计闭环：从需求→原理图→仿真矩阵→AC环路→中文报告。触发词：LTspice、仿真、电源设计、.asc、网表、波形、逆变、谐振、buck/boost/反激。"
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [ltspice, simulation, power-electronics, circuit-design, mcp]
    related_skills: [matlab-simulink-power-electronics, hermes-provider-config]
---

# LTspice 电源设计闭环

通过 `ltspice-local`（零依赖 MCP，7 工具，注册名 `mcp__ltspice__*`）完成：需求契约 → 先算后画 → 增量构建门控 → 仿真矩阵（时域+AC）→ 结果归因 → 中文报告。**所有面向用户的注释与报告默认中文。**

## MCP 工具契约（v2）

工具序列：`ltspice_local_status` → `ltspice_local_validate` → `ltspice_local_modify`（或 `insert_component`）→ `ltspice_local_run` → `ltspice_local_read_log` / `ltspice_parse_meas(已归档,见ltspice-local)` → `ltspice_export_waveform(已归档,见ltspice-local)` / `ltspice_ac_loop(已归档,见ltspice-local)` → `ltspice_local_generate_report`。

| 工具 | 用途 |
| --- | --- |
| `ltspice_local_status` | 工作区与 LTspice 可执行文件可用性检查（任何操作前必调） |
| `ltspice_local_validate` | 检查 .asc/.cir/.net 结构、仿真指令、非 ASCII 风险 |
| `ltspice_local_inspect_netlist` | 读同前缀 .net，汇总器件引脚/网络（运行后门禁） |
| `ltspice_local_modify` | operation: `set_component_value` / `set_directive` / `replace_literal` / `insert_component` |
| `ltspice_local_run` | 批处理仿真 `LTspice.exe -b`，返回日志摘要、错误、.meas、产物 |
| `ltspice_local_read_log` | 汇总 .log 错误/警告/.meas |
| `ltspice_parse_meas(已归档,见ltspice-local)` | 结构化 .meas 解析（含 .step 步进归因，新版 TSV 格式） |
| `ltspice_list_artifacts(已归档,见ltspice-local)` | 列出同前缀全部产物 |
| `ltspice_export_waveform(已归档,见ltspice-local)` | 从 .raw 导出 CSV；支持差分 `V(a,b)` 与复数（AC） |
| `ltspice_ac_loop(已归档,见ltspice-local)` | AC 环路分析：0dB 穿越频率、相位裕度、增益裕度 |
| `ltspice_local_generate_report` | 生成中文 Markdown 报告 |
| `ltspice_open_schematic(已归档,见ltspice-local)` / `open_waveform` | GUI 打开已验证文件（仅打开，不做 GUI 操作） |

**铁律**：用 MCP 工具，不用未文档化的 shell 替代。`ltspice_local_status` 是任何电路编辑/仿真前的必做健康检查。原生工具不可用时**如实报告限制**，不得谎称完成了 GUI/视觉检查。

## 选择入口路径

1. **规格 → 电路**：用户给电气需求。先记录假设，再创建可编辑 `.asc` 与网表。
2. **已有原理图**：用户给 `.asc`。先保留原件（`ltspice_local_modify` 自动建 `.bak`，勿删），`ltspice_local_validate` 后再改。
3. **已有网表**：用户给 `.cir`/`.net`。直接仿真审查。说明网表不证明布局；仅当用户要求可视化学习图时才另建 `.asc`。

## 1. 建立设计契约

改动电路前先建 `<stem>_requirements.md`，记录提供的值与每个假设。

| 项 | 必填信息 |
| --- | --- |
| 电气 | 输入范围、输出、连续/峰值负载、效率目标、纹波限与测量带宽 |
| 动态 | 启动条件、负载阶跃端点/斜率、允许过冲/下冲、开关频率或控制器偏好 |
| 物理 | 隔离、环境温度、散热、尺寸/成本约束、安规边界 |
| 仿真 | LTspice 模型可用性、模型来源、所需 corner、必出图与 `.meas` |

仅当缺失项改变拓扑/隔离边界/通过判据时才问一个澄清问题；否则用保守假设并在 requirements 与报告中标注 `假设`。

## 2. 选择模型与拓扑

选能测出目标行为的最简拓扑，声明模型层级：

- `器件级`：厂商控制器与器件模型可用；可用于开关与应力结论。
- `行为级`：控制器/反馈被近似；只用于拓扑学习与相对趋势。
- `理想级`：只用于首轮方程；不得声称纹波、损耗、启动或环路性能。

离线/隔离变换器必须显式声明：LTspice 结果**不证明**爬电距离、电气间隙、绝缘协调、热安全、EMI、浪涌或量产合规。不得把近似定频模型说成现代 QR/谷底开关控制器。

## 3. 先算后画

在 `<stem>_design.md` 记录控制方程：占空比范围、平均/峰值/RMS 电流、电感/变压器值、电容纹波电流、半导体电压/电流应力、反馈/补偿假设。

选型留声明的裕量。反激设计必须含匝比、励磁电感、反射电压、峰值电流、复位/去磁检查、钳位/吸收假设。物理参数未知时算范围，不编造精确值。

## 4. 创建或审查原理图

新电路生成**真实连线的 .asc**（不是截图/纯文本网表）。布局顺序：输入源/滤波 → 功率级 → 整流/输出 → 反馈/控制。功率开关回路紧凑，测量节点全部加标签，高低压/原副边分区。

**布局纪律（强制）**：功率路径与控制在视觉上分离——所有控制/驱动电压源（PULSE 源、基准、比较器）收拢到电路右侧/下方的独立控制区，用 **net 标签**（`VGH1` 等）连接被控器件，禁止在器件附近就地放源、禁止长导线穿场。完整规范（分区/对齐/命名/net 标签/指令区/网格/验收清单）见 [references/layout-guidelines.md](references/layout-guidelines.md)，创建或审查任何 .asc 前必读。

**精修/交付视觉规范**：教学图与交付图使用 `power_supply_layout_profile`（左→右 输入/滤波→原边开关环→隔离→副边整流/输出→反馈/控制；相邻功率器件 anchor 间距 ≥120；分区边界用 `RECTANGLE Normal x1 y1 x2 y2 1` 虚线，禁止用 WIRE 拼分区框）——见 [references/layout-and-handoff.md](references/layout-and-handoff.md)。正交几何、引脚直线引出、端口 IOPIN、地符号竖茎、标签留白与中文安全规则见 [references/schematic-visual-style.md](references/schematic-visual-style.md)。精修布局后运行 `python <skill>/scripts/ltspice_handoff_audit.py --asc <file> --layout-profile power_supply --require-input-ports --min-ground-stem 32 --min-wire-segment 32` 做静态审计；矩形/间距/编码/视觉警告一律标 `NOT CHECKED` 直至打开或渲染确认。

### Verification / Handoff 分离模式（交付强制）

- **Verification 模式**：在源文件的临时副本或分支上工作，`.meas`、波形导出、负载/输入扫描、诊断标签只加在 verification 副本。报告中记录源路径、源 SHA-256、LTspice 版本、模型文件、验证时间戳。全矩阵通过并核对日志后才能判 `PASS`。
- **Handoff 模式**：交付前从 `.asc/.cir` 删除 `.meas` 与仅测量用标签（除非用户明确要求保留）；保留 `.param/.model/.include/.lib`、耦合语句、分析指令与功能标签。清理后跑一次短 ASC 冒烟测试 + 权威 `.cir` 运行；删除临时冒烟产物并终止子进程。**不得**把 verification 报告当作清理后源码的报告——必须声明测量来自清理前的 verification 运行。交付审计命令：`ltspice_handoff_audit.py --asc <handoff.asc> --cir <handoff.cir> --layout-profile power_supply --require-input-ports --min-ground-stem 32 --min-wire-segment 32 --handoff`，残留 `.meas`、缺 `.tran`、缺模型/参数、电源 profile 缺虚线分区框都必须 FAIL。

已有文件先 `ltspice_local_validate`。`ltspice_local_modify` 只用于元件值/指令/字面量替换，自动建 `.bak`。**不要**从文本编辑声称自动布局/布线质量。`ltspice_open_schematic(已归档,见ltspice-local)` 仅在文件有效且用户要求 GUI 检查时使用。

### 增量构建门控（强制）

小步构建：每次只放 1–2 个功率器件/无源件 → 停 → `ltspice_local_validate`。每次移动/连线后跑 `ltspice_local_run` + `ltspice_local_inspect_netlist`，对照拓扑表比对器件引脚网络。文件能打开 ≠ 通过。每个门记录 `PASS` / `FAIL` / `NOT CHECKED`。

判定模块通过前必须全部满足：
- 符号与导线数量符合预期；
- 生成网表无意外共享 drain/gate/source 或线圈/地网络；
- 日志无错误且 `simulation_pass=true`；
- 实测功率/电流/电压满足设计契约；
- 最终 .asc/.raw/.log/CSV 时间戳来自同一次运行；
- 非 ASCII 标签已在 LTspice GUI 目检（`ltspice_local_validate` 只能标记编码风险，不能证明 GUI 可读）。

## 5. 构建仿真矩阵

`.tran`/`.step`/`.meas` 直接映射每条需求。**必须含稳态窗口测量**，不只给波形截图。

功率级最小时域矩阵：
1. 标称输入、额定负载启动。
2. 最小/最大输入、额定负载。
3. 稳态后输出纹波（记录时间窗与 PP 定义）。
4. 负载阶跃（显式初/终负载、边沿时间、观察窗）。
5. 开关/二极管/同步管/电感/变压器电流与输出电容应力。

**AC 环路矩阵（v2 新增，补偿设计必做）**：
- `.ac dec N fmin fmax` + 断开环路注入探针（如 `V(out)` 开环响应）；
- `ltspice_ac_loop(已归档,见ltspice-local)` 读穿越频率、相位裕度（目标 45°–60°）、增益裕度（≥10dB）；
- 每条补偿结论必须附 AC 数据，禁止只凭时域波形声称稳定。

拓扑可改变工作模式时加轻载/空载 corner；隔离变换器加最小输入最大负载、最大输入轻载应力检查。

## 6. 运行、检查、迭代

1. `ltspice_local_validate`；结构问题即停。
2. `ltspice_local_run` 带合理超时；要求 `simulation_pass=true`。
3. `ltspice_local_read_log` + `ltspice_local_inspect_netlist`；有错误或引脚网络错即停。
4. `ltspice_export_waveform(已归档,见ltspice-local)` 从**该次运行**产生的 raw 导出（注意 raw 节点名全小写，`V(a,b)` 差分自动合成）。
5. `ltspice_parse_meas(已归档,见ltspice-local)` 读 .meas；**每个结论必须能指出"哪个 step 参数组合 + 哪个 meas"**（.step 归因纪律），禁止"扫了 N 组只报一个数"。
6. `ltspice_local_generate_report` 生成 `<stem>_report.md`，再补工程解读与假设。

每次只迭代一组参数（功率级尺寸、补偿或测试激励）。每次编辑说明：改了什么、为什么、针对哪个指标。禁止同一次迭代调多个无关参数。

## 失败处理

| 触发 | 第一步 | 仍无法解决 |
| --- | --- | --- |
| 读原理图截图怀疑指令被改 | **先 `ltspice_local_validate` + grep 磁盘 .asc 核对**，读图工具对密集小字（.param/.tran/.meas/PULSE）会幻觉误读，绝不以截图文字为准下电气结论 | 文件与截图不符时以文件为准，并向用户说明读图不可靠 |
| 缺厂商模型 | 找本地 LTspice 模型并验证引脚/参数 | 用行为级替代，受影响结论降级为非器件级 |
| 工作点/瞬态不收敛 | 读日志，查浮空节点、初始条件、源爬坡、不现实理想元件 | 一次只加一个收敛辅助；仍不收敛则报告"未验证" |
| 仿真超时 | 查步长、开关频率、.step 数、保存变量 | 只降非关键测试分辨率；保留通过/失败观察窗并记录妥协 |
| 无 .raw/.meas | 查指令与日志路径后重跑 | 通过 `ltspice_local_modify` 补指令；不得从绘图图片推断数值 |
| 需求不达标 | 找限制指标与其 corner | 改对应计算和一组参数重跑受影响矩阵；持续失败则如实报失败 |
| 引脚网络/视觉重叠不确定 | 检查生成的 .net 并开原理图 | 标 `NOT CHECKED`；不得仅凭截图/文本编辑判通过 |
| 符号旋转后引脚浮空（g_xxx floating / nc_xx 警告） | **R90/R180/R270 旋转会改变 PIN 坐标**，FLAG/net 标签必须按旋转后的实际引脚放置；先 `ltspice_local_run` 看 warning 再信布局 | 优先用 R0 竖放 + 加宽画布/调列距解决文字溢出，别依赖旋转；仍旋转则先用最小电路实测引脚坐标 |
| 非 ASCII 标签渲染异常 | 原理图保持 ASCII 安全，中文说明放 Markdown | 报 GUI 编码未解决；不得声称中文标签可读 |
| AC 无数据/相位翻转 | 检查探针断环位置与 .ac 指令 | 换注入点重跑；无环路数据不得下稳定性结论 |
| 交付件残留 .meas/重复标签/验证产物 | 跑 `scripts/ltspice_handoff_audit.py --handoff` 并比对源/报告时间戳 | 停止交付直至审计通过；报告必须注明测量来自清理前的 verification 副本 |
| 分区框被当成电气连线 | 把多段 WIRE 换回 `RECTANGLE Normal ... 1` 并重跑布局审计 | 图形对象未被 LTspice 接受前标 `NOT CHECKED` |
| 开关级半桥仿真空转（SWN 恒定分压、Vout=0） | **先查体二极管方向**：NMOS 体二极管 S→D 导通，高边 `D1 SWN VBUS`（阳极=SWN）、低边 `D2 0 SWN`（阳极=0）；再查次级整流 D5/D6 方向（负半周从 0 流向交流端） | 逐器件核对 .net 引脚网络后再改，一次只改一组 |
| .cir 网表第一行被吞 | **LTspice 把 .cir 首行当标题行忽略**，首行放元件会报 "does not contain a node" | 首行写 `* 注释` 或空行 |
| raw 波形解析错乱 | LTspice 24 raw：**time 是 double(8B)，其余变量 float32**，每点 = 8 + (nvars-1)×4；header 是 UTF-16LE 无 BOM，`Binary:\n` 后直接是数据 | 用 `raw_export.py`（G:\Hermes\mcp\ltspice-local\）解析；变量 0 是 time |
| SW 符号引脚 | sw.asy R0：A=(x,y+16) B=(x,y+96) NC+=(x−48,y+80) NC−=(x−48,y+32)；diode R0 +=(x+16,y) −=(x+16,y+64)，R180 +=(x−16,y) −=(x−16,y−64) | 生成 .asc 前先解 lib.zip 查符号；旋转后跑 run 看 warning |

## 7. 交付闭环

交付链接/路径：requirements、design 计算、`.asc`、源 `.cir/.net`（如适用）、`.log`、`.raw`、导出 CSV、中文 Markdown 报告。**注明测量来自临时 verification 副本还是最终 handoff 源**。

报告必须含：通过/失败表、最差 corner、启动结果、纹波、负载阶跃响应、器件应力、警告/错误、模型层级、未解决问题、下一步工程动作。区分 `仿真通过` 与 `可量产`；前者永远不推导后者。

## 与 Codex 版（ltspice-power-design 插件）差异

- 工具集换成 `ltspice-local`（零依赖版；v2 的 `ltspice_insert_component`、`ltspice_parse_meas(已归档,见ltspice-local)`、`ltspice_ac_loop(已归档,见ltspice-local)`，`export_waveform` 支持差分/复数——均已归档 GitHub `Heart-warm/ltspice-legacy-archive`）。
- 新增 §5 AC 环路矩阵与 §6 .step 归因纪律。
- 网表插入元件用 `ltspice_local_modify(operation='insert_component', ...)`；`.asc` 插入仅生成 SYMBOL 记录，**必须 GUI 目检连线**。
- 移植自 Codex 插件的 `references/layout-and-handoff.md`、`references/schematic-visual-style.md`、`scripts/ltspice_handoff_audit.py`（原版为英文，本技能将其融入中文布局纪律并保持命令兼容）。
