# LTspice Schematic Visual Style

Use this profile for polished power-electronics learning schematics and editable handoff `.asc` files.

## 1. Compose Functional Geometry

- Arrange power flow from left to right and group each functional block inside its own dashed graphical rectangle.
- Build major current paths as recognizable rectangles or orthogonal loops. Do not place a series path as a diagonal staircase across the sheet.
- Align repeated or complementary devices on shared rows or columns with consistent spacing.
- Draw a full-wave bridge as two aligned vertical diode legs between a shared top positive bus and a shared bottom return bus. Put the two AC nodes at the leg midpoints.
- Place parallel output components side by side between the same top and bottom buses.
- Keep isolation components centered between primary and secondary blocks and align their terminals horizontally when the topology permits.

## 2. Route Leads Before Turns

- Use orthogonal wires only.
- Extend each component pin in its natural direction before the first 90-degree turn, junction, bus, or off-page label.
- Require at least 32 LTspice coordinate units of straight lead; prefer 64 units when the canvas permits.
- Do not attach a bus corner, ground triangle, or port polygon directly to a component pin.
- Keep all wire segments at least 32 coordinate units unless a compact symbol requires a documented exception.

The wire-length audit is a coarse gate. It does not prove that every symbol pin has enough visual breathing room; confirm this in the rendered schematic.

## 3. Standardize Net Ports

- For the uniform-port visual profile, give every named non-ground `FLAG x y <net>` a same-coordinate `IOPIN x y In` entry.
- Apply the rule to every occurrence of a repeated net label, not only one side of an off-page connection.
- Exempt only ground flags whose net name is `0`, unless the user explicitly requests another exception.
- Count the result mechanically: `non-ground FLAG count == In IOPIN count` and no same-coordinate mapping is missing.

This is a visual convention requested for these handoff schematics. It intentionally uses `Input` even for labels such as `OUT`; do not infer electrical signal direction from the port polygon.

## 4. Give Ground Symbols A Stem

- Put each ground symbol below its bus or component.
- Connect it with a dedicated vertical downward wire of at least 32 coordinate units; prefer 64 units.
- Do not place `FLAG x y 0` directly on a horizontal bus, corner, or component pin.
- Align multiple ground stems where that improves symmetry, but never connect isolated primary and secondary returns electrically merely for appearance.

## 5. Protect Labels And Whitespace

- Keep instance names, values, net labels, and comments out of device bodies and wires.
- Move `WINDOW 0/3` attributes or enlarge spacing before hiding attributes.
- Keep labels horizontal where practical. Add a short orthogonal stub when a label on a vertical bridge leg would collide with diode names or values.
- Use consistent margins inside section rectangles and leave visible whitespace around the power loop.

## 6. Use Chinese Descriptions Safely

- Write titles, section names, functional descriptions, assumptions, and reports in Chinese unless the user requests another language.
- Keep SPICE directives, component references, parameter identifiers, and functional net names ASCII-safe.
- Validate the exact `.asc` encoding with the configured LTspice version. A text decoder or static audit alone does not prove GUI readability.
- After an encoding change, run LTspice, inspect the generated netlist comments, and open or render the schematic. Reject mojibake even when the simulation succeeds.
- On the validated Windows LTspice 24.1.9 setup, UTF-16LE without a BOM preserved Chinese and parsed successfully; treat this as a tested fallback, not a universal default.

## 7. Mandatory Visual Gate

Before delivery, record each item as `PASS`, `FAIL`, or `NOT CHECKED`:

| Gate | Acceptance condition |
|---|---|
| Functional composition | Major loops are rectangular/orthogonal and devices do not form diagonal staircases |
| Alignment | Repeated devices and buses share deliberate rows/columns |
| Lead breathing room | Pins extend straight before turns, junctions, buses, grounds, or ports |
| Port completeness | Every non-ground `FLAG` has a same-coordinate `IOPIN ... In` |
| Ground stems | Every ground flag has a dedicated downward vertical stem |
| Label clearance | No instance/value/net/comment text overlaps symbols or wires |
| Language | Descriptive text is Chinese and renders without mojibake |
| Electrical round trip | LTspice run, log review, and generated-netlist pin mapping all pass |

Do not declare the visual gate passed from ASC text inspection alone. Open or render the schematic; otherwise mark the visual-only rows `NOT CHECKED`.
