# Layout And Handoff Profiles

## `power_supply_layout_profile`

Use this profile for offline, isolated, or switching power supplies.

- Use the left-to-right order `input/filter -> primary switch loop -> isolation -> secondary rectifier/output -> feedback/control`.
- Keep the control block below the power stage with at least 160 LTspice coordinate units of vertical clearance from the highest power-stage symbol anchor.
- Keep at least 120 coordinate units between neighboring power-stage symbol anchors unless a wire loop requires a shorter local connection.
- Use a sheet large enough that symbol attributes have whitespace; enlarge the canvas before compressing device labels.
- Draw section boundaries with `RECTANGLE Normal x1 y1 x2 y2 1` (style `1` = dashed). Do not build section boxes from electrical `WIRE` entries.
- Keep the isolation boundary as graphical dashed lines, separate from electrical nets.
- Keep only functional net labels in the handoff schematic. Measurement-only labels may be removed after a round-trip netlist check.
- Do not hide `InstName` or `Value` fields by default; move them with `WINDOW 0/3` or increase spacing when they collide.
- For polished learning or handoff schematics, apply the orthogonal geometry, lead, port, ground, and language rules in [schematic-visual-style.md](schematic-visual-style.md).

Run `scripts/ltspice_handoff_audit.py --asc <file> --layout-profile power_supply --require-input-ports --min-ground-stem 32 --min-wire-segment 32` after polished layout edits. Treat any rectangle, spacing, encoding, or manual visual warning as `NOT CHECKED` until the schematic is opened or rendered for visual review.

## `verification_handoff_mode`

Keep verification artifacts separate from handoff sources.

### Verification mode

- Work on a temporary copy or a verification branch of the source.
- Add `.meas`, waveform exports, load/input sweeps, and diagnostic labels only to the verification copy.
- Record the source path, source hash, LTspice version, model files, and the verification timestamp in the report.
- Run the full affected matrix and inspect the log before calling the result `PASS`.

### Handoff mode

- Remove `.meas` directives and measurement-only labels from `.asc` and `.cir` unless the user explicitly requests them.
- Preserve `.param`, `.model`, `.include/.lib`, coupling statements, analysis directives, and functional labels required by behavioral expressions.
- Run a short ASC smoke-test and the authoritative `.cir` run after cleanup.
- Delete temporary `.asc/.net/.raw/.log` smoke artifacts and terminate child LTspice processes.
- Do not reuse a verification report as if it came from the cleaned source; state that its measurements came from the pre-cleanup verification run.

The handoff audit must fail on leftover `.meas` directives, missing `.tran`, missing models/parameters, or missing dashed section rectangles in the power-supply profile.
