#!/usr/bin/env python3
"""生成开关级 LLC verification .asc（UTF-8 中间格式，随后转 UTF-16LE）。
引脚坐标基于 F:/LTspice/lib.zip 符号库实测：
- sw R0: A=(x,y+16) B=(x,y+96) NC+=(x-48,y+80) NC-=(x-48,y+32)
- diode R0: +=(x+16,y) -=(x+16,y+64)；R180: +=(x-16,y) -=(x-16,y-64)
- cap R0: A=(x+16,y) B=(x+16,y+64)；R90: A=(x,y+16) B=(x-64,y+16)
- ind R0: A=(x+16,y+16) B=(x+16,y+96)；R90: A=(x-16,y+16) B=(x-96,y+16)
- res R0: A=(x+16,y+16) B=(x+16,y+96)
- voltage R0: +=(x,y+16) -=(x,y+96)
"""
from pathlib import Path

OUT = Path(r"G:\CodexPrj\llc_switching_400V_24V\llc_switching_verification.asc")

lines = []
def L(s): lines.append(s)

L("Version 4")
L("SHEET 1 2200 1280")
L("TEXT 64 48 Left 4 ;开关级 LLC 谐振变换器：400V 直流转 24V / 100W")
L("TEXT 64 80 Left 2 ;行为级开关模型（理想 SW + 体二极管 + Coss）；半桥互补驱动含死区，验证 ZVS。")
L("RECTANGLE Normal 48 144 928 704 1")
L("RECTANGLE Normal 960 144 1296 704 1")
L("RECTANGLE Normal 1328 144 2112 704 1")
L("TEXT 80 168 Left 3 ;原边半桥与谐振网络")
L("TEXT 992 168 Left 3 ;隔离变压器")
L("TEXT 1360 168 Left 3 ;桥式整流与输出滤波")

# ---------- 输入电源 ----------
L("WIRE 96 224 96 336")           # VIN + -> VBUS 母线
L("WIRE 96 416 96 480")           # VIN - -> 地
L("FLAG 96 480 0")
L("SYMBOL voltage 96 320 R0")     # VIN: +=(96,336), -=(96,416)
L("WINDOW 0 24 16 Left 2")
L("WINDOW 3 24 200 Left 2")
L("SYMATTR InstName VIN")
L("SYMATTR Value {VBUSDC}")

# ---------- 原边半桥 ----------
L("WIRE 96 224 336 224")          # VBUS 母线 y=224
L("WIRE 160 304 160 400")         # SWN 竖线 (Q1.B -> Q2.A)
L("WIRE 160 304 320 304")         # SWN -> D1BD.+ / C1.B
L("WIRE 160 320 464 320")         # SWN -> CRES.B
L("WIRE 160 400 160 448")         # SWN 竖线延长（≥32）
L("WIRE 160 448 320 448")         # SWN -> D2BD.- / C2.A
L("WIRE 224 240 224 192")         # D1BD - -> VBUS（≥32 竖茎）
L("WIRE 320 240 320 192")         # C1 A -> VBUS（≥32 竖茎）
L("WIRE 160 480 320 480")         # 0 -> D2BD.+ / C2.B / Q2.B
L("FLAG 160 352 SWN")
L("IOPIN 160 352 In")
L("FLAG 96 224 VBUS")
L("IOPIN 96 224 In")
L("FLAG 112 288 GATEH")           # Q1 NC+
L("IOPIN 112 288 In")
L("FLAG 112 240 0")               # Q1 NC-
L("FLAG 112 464 GATEL")           # Q2 NC+
L("IOPIN 112 464 In")
L("FLAG 112 416 0")               # Q2 NC-
L("WIRE 160 480 160 544")         # Q2 B 地茎（向上 64）
L("FLAG 160 544 0")               # Q2 B = GND（茎底部）
L("WIRE 112 240 112 192")         # Q1 NC- 地茎（≥32）
L("WIRE 112 416 112 368")         # Q2 NC- 地茎（≥32）
L("SYMBOL sw 160 208 R0")
L("WINDOW 0 24 16 Left 2")
L("WINDOW 3 24 96 Left 2")
L("SYMATTR InstName Q1")
L("SYMATTR Value MYSW")
L("SYMBOL sw 160 384 R0")
L("WINDOW 0 24 16 Left 2")
L("WINDOW 3 24 96 Left 2")
L("SYMATTR InstName Q2")
L("SYMATTR Value MYSW")
L("SYMBOL diode 240 304 R180")    # D1BD: +=(224,304)=SWN, -=(224,240)=VBUS
L("WINDOW 0 24 72 Left 2")
L("WINDOW 3 24 0 Left 2")
L("SYMATTR InstName D1BD")
L("SYMATTR Value DBD")
L("SYMBOL diode 240 480 R180")    # D2BD: +=(224,480)=0, -=(224,416)=SWN
L("WINDOW 0 24 72 Left 2")
L("WINDOW 3 24 0 Left 2")
L("SYMATTR InstName D2BD")
L("SYMATTR Value DBD")
L("SYMBOL cap 304 240 R0")        # C1: A=(320,240)=VBUS, B=(320,304)=SWN
L("WINDOW 0 0 32 VBottom 2")
L("WINDOW 3 32 32 VTop 2")
L("SYMATTR InstName C1")
L("SYMATTR Value 150p")
L("SYMBOL cap 304 416 R0")        # C2: A=(320,416)=SWN, B=(320,480)=0
L("WINDOW 0 0 32 VBottom 2")
L("WINDOW 3 32 32 VTop 2")
L("SYMATTR InstName C2")
L("SYMATTR Value 150p")

# ---------- 谐振网络 ----------
L("WIRE 528 320 608 320")         # CRES.A -> LR.B (NCR 线)
L("WIRE 688 320 816 320")         # LR.A -> PRI 标签
L("WIRE 816 320 816 416")         # PRI -> LPRI.A
L("WIRE 816 496 816 576")         # LPRI.B -> 地
L("FLAG 816 576 0")
L("FLAG 568 320 NCR")
L("IOPIN 568 320 In")
L("FLAG 768 320 PRI")
L("IOPIN 768 320 In")
L("SYMBOL cap 528 304 R90")       # CRES: B=(464,320)=SWN, A=(528,320)=NCR
L("WINDOW 0 0 32 VBottom 2")
L("WINDOW 3 32 32 VTop 2")
L("SYMATTR InstName CRES")
L("SYMATTR Value {CRVAL}")
L("SYMATTR SpiceLine Rser=45m")
L("SYMBOL ind 704 304 R90")       # LR: B=(608,320)=NCR, A=(688,320)=PRI
L("WINDOW 0 0 56 VBottom 2")
L("WINDOW 3 32 56 VTop 2")
L("SYMATTR InstName LR")
L("SYMATTR Value {LRVAL}")
L("SYMATTR SpiceLine Rser=80m")
L("SYMBOL ind 800 400 R0")        # LPRI: A=(816,416)=PRI, B=(816,496)=0
L("SYMATTR InstName LPRI")
L("SYMATTR Value {LMVAL}")
L("SYMATTR SpiceLine Rser=140m")

# ---------- 隔离变压器 ----------
L("WIRE 1056 352 1216 352")
L("WIRE 1056 432 1216 432")
L("FLAG 1056 352 SECA")
L("IOPIN 1056 352 In")
L("FLAG 1056 432 SECB")
L("IOPIN 1056 432 In")
L("SYMBOL ind 1040 336 R0")       # LSEC: A=(1056,352)=SECA, B=(1056,432)=SECB
L("SYMATTR InstName LSEC")
L("SYMATTR Value {LSVAL}")
L("SYMATTR SpiceLine Rser=12m")
L("SYMBOL res 1200 336 R0")       # RSEC 1Meg 并联观察
L("SYMATTR InstName RSEC")
L("SYMATTR Value 1Meg")

# ---------- 次级整流与输出 ----------
L("WIRE 1392 256 2016 256")       # OUT 母线
L("WIRE 1392 256 1392 320")       # D3 - -> OUT
L("WIRE 1552 256 1552 320")       # D4 - -> OUT
L("WIRE 1392 384 1392 448")       # D3 + <-> D5 + (SECA 线)
L("WIRE 1552 384 1552 448")       # D4 + <-> D6 + (SECB 线)
L("WIRE 1392 448 1392 512")       # SECA -> D5 +
L("WIRE 1552 448 1552 512")       # SECB -> D6 +
L("WIRE 1392 512 1392 576")       # D5 - -> 地
L("WIRE 1552 512 1552 576")       # D6 - -> 地
L("WIRE 1392 576 2016 576")       # 地母线
L("WIRE 1664 576 1664 640")       # 地符号引线
L("WIRE 1824 400 1824 256")       # COUT A -> OUT
L("WIRE 1824 464 1824 576")       # COUT B -> 地
L("WIRE 2016 384 2016 256")       # RLOAD A -> OUT
L("WIRE 2016 464 2016 576")       # RLOAD B -> 地
L("FLAG 1392 416 SECA")
L("IOPIN 1392 416 In")
L("FLAG 1552 416 SECB")
L("IOPIN 1552 416 In")
L("FLAG 1664 256 OUT")
L("IOPIN 1664 256 In")
L("FLAG 1664 640 0")
L("SYMBOL diode 1408 384 R180")   # D3: +=(1392,384)=SECA, -=(1392,320)=OUT
L("WINDOW 0 24 72 Left 2")
L("WINDOW 3 24 0 Left 2")
L("SYMATTR InstName D3")
L("SYMATTR Value DSEC")
L("SYMBOL diode 1568 384 R180")   # D4: +=(1552,384)=SECB, -=(1552,320)=OUT
L("WINDOW 0 24 72 Left 2")
L("WINDOW 3 24 0 Left 2")
L("SYMATTR InstName D4")
L("SYMATTR Value DSEC")
L("SYMBOL diode 1408 512 R180")   # D5: +=(1392,512)=SECA, -=(1392,448)=0
L("WINDOW 0 24 72 Left 2")
L("WINDOW 3 24 0 Left 2")
L("SYMATTR InstName D5")
L("SYMATTR Value DSEC")
L("SYMBOL diode 1568 512 R180")   # D6: +=(1552,512)=SECB, -=(1552,448)=0
L("WINDOW 0 24 72 Left 2")
L("WINDOW 3 24 0 Left 2")
L("SYMATTR InstName D6")
L("SYMATTR Value DSEC")
L("SYMBOL cap 1808 400 R0")       # COUT: A=(1824,400)=OUT, B=(1824,464)=0
L("WINDOW 0 32 8 Left 2")
L("WINDOW 3 32 56 Left 2")
L("SYMATTR InstName COUT")
L("SYMATTR Value 220u")
L("SYMATTR SpiceLine Rser=18m")
L("SYMBOL res 2000 368 R0")       # RLOAD: A=(2016,384)=OUT, B=(2016,464)=0
L("WINDOW 0 40 32 Left 2")
L("WINDOW 3 40 68 Left 2")
L("SYMATTR InstName RLOAD")
L("SYMATTR Value {RLOADVAL}")

# ---------- 控制区（右下，net 标签连接） ----------
L("RECTANGLE Normal 1632 704 2112 1040 1")
L("TEXT 1664 728 Left 3 ;栅驱动控制区（死区 300ns）")
L("WIRE 1696 784 1696 864")
L("WIRE 1856 784 1856 864")
L("FLAG 1696 784 GATEH")
L("IOPIN 1696 784 In")
L("FLAG 1856 784 GATEL")
L("IOPIN 1856 784 In")
L("WIRE 1696 864 1696 896")       # VGH 地茎（向上 32）
L("WIRE 1856 864 1856 896")       # VGL 地茎（向上 32）
L("FLAG 1696 896 0")              # VGH 地（茎底部）
L("FLAG 1856 896 0")              # VGL 地（茎底部）
L("SYMBOL voltage 1696 768 R0")   # VGH: +=(1696,784)=GATEH, -=(1696,864)=0
L("WINDOW 0 24 16 Left 2")
L("WINDOW 3 24 200 Left 2")
L("SYMATTR InstName VGH")
L("SYMATTR Value PULSE(0 15 0 20n 20n {TSW/2-TDEAD} {TSW})")
L("SYMBOL voltage 1856 768 R0")   # VGL: +=(1856,784)=GATEL, -=(1856,864)=0
L("WINDOW 0 24 16 Left 2")
L("WINDOW 3 24 200 Left 2")
L("SYMATTR InstName VGL")
L("SYMATTR Value PULSE(0 15 {TSW/2} 20n 20n {TSW/2-TDEAD} {TSW})")

# ---------- 指令区 ----------
L("TEXT 64 1080 Left 3 ;功能参数")
L("TEXT 64 1120 Left 2 !.param VBUSDC=400 FSW=100k TSW={1/FSW} TDEAD=300n")
L("TEXT 64 1152 Left 2 !.param LRVAL=100u CRVAL=25.33n LMVAL=500u NPRINS=7.95")
L("TEXT 64 1184 Left 2 !.param LSVAL={LMVAL/(NPRINS*NPRINS)} RLOADVAL=5.76")
L("TEXT 64 1216 Left 2 !KMAIN LPRI LSEC 0.9995")
L("TEXT 64 1248 Left 2 !.model MYSW SW(Ron=10m Roff=1Meg Vt=5 Vh=1)")
L("TEXT 64 1280 Left 2 !.model DBD D(Is=1p Rs=10m N=1)")
L("TEXT 64 1312 Left 2 !.model DSEC D(Is=2u Rs=15m N=1.06 Eg=0.69)")
L("TEXT 64 1344 Left 2 !.options reltol=0.003 abstol=20n vntol=20u trtol=7 method=gear gmin=1e-10")
L("TEXT 64 1376 Left 2 !.tran 0 8m 0 100n")
L("TEXT 64 1408 Left 2 !.meas TRAN VOUT_AVG AVG V(OUT) FROM=7m TO=8m")
L("TEXT 64 1440 Left 2 !.meas TRAN VOUT_PP PP V(OUT) FROM=7m TO=8m")
L("TEXT 64 1472 Left 2 !.meas TRAN IR_RMS RMS I(LR) FROM=7m TO=8m")
L("TEXT 64 1504 Left 2 !.meas TRAN IR_PK MAX I(LR) FROM=7m TO=8m")
L("TEXT 64 1536 Left 2 !.meas TRAN VCR_PK MAX V(NCR) FROM=7m TO=8m")
L("TEXT 64 1568 Left 2 !.meas TRAN VSW_DEADEND_AVG AVG V(SWN) FROM=7.99985m TO=7.99997m")
L("TEXT 64 1600 Left 2 !.meas TRAN VSW_Q2DEAD_MAX MAX V(SWN) FROM=7.9948m TO=7.99499m")

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"written {len(lines)} lines -> {OUT}")
