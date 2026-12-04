# Successor layout format (.buil) — reverse-engineering notes

Read-only parser: `twoonone/formats/buil.py` (not used by the build; for measuring the successor's layouts). Source files come from the user's own
successor system applets: `romfs/UI/Layout2Archive/*.blarc.zs` (zstd → SARC of `.buil`).
No public documentation or tool exists for this format (checked 2026-12); everything here
was inferred from the files and checked against layouts with a known look.

## Container

- `BFFH` header; sections `BFSI` 'Default' (data) and 'StringPool'.
- All references are absolute 64-bit file offsets. Strings are NUL-terminated.
- `UIL` tag at 0xf8, root object at 0x100: +0x10 → layout name, descriptor groups of
  0x20 bytes from 0x118: `(→ names[n], → records[n], → hashes[n], u32 n, u32 8)`.

| group | records | content | evidence |
|---|---|---|---|
| 0 | 68 B | every pane (geometry, tree) | names in tree order; parent indices form a tree |
| 1 | 64 / 112 B | materials of pictures and texts | names = exactly the P_ / T_ panes |
| 2 | 24 B | pictures → shape node | names = the P_ panes |
| 3 | 168 B | texts | names = the T_ panes |
| 4 | 8 B | `A_` auto-layout containers | names |
| 5–7 | – | unused here (other pane kinds) | n = 0 |

After the groups (root +0x118): colour bindings (`→ array`, `u32 n`), then auto-layout
constraints and further tables (not decoded yet).

## Pane record (68 bytes)

| offset | field | evidence (LCmnMeterDataMngSide) |
|---|---|---|
| +16 | f32 scale x, y | 1, 1 everywhere |
| +28 / +32 | f32 translate x, y | meter end caps at x −230 (track 480 wide minus the cap) |
| +40 | i32 parent index | consistent tree; root −1 |
| +44 / +48 | f32 width, height | track 480×16, frame 490×20, cap 2×16 |
| +52 | i32 end of subtree | first index after the pane's descendants |

A pane's index is its position in group 0.

## Picture shape node (48 bytes)

`u64 mask`, then one pointer per set bit:
- bit 0 corners → 4 × → `(f32 exponent, f32 radius)`: (2, 16) on the meter = circular
  corners of radius 16, clamped to half the height (screenshot: both ends fully round).
- bit 1 border → `(u32 mode, f32 width)`: frame (2, 3.0). Screenshot: 3 px band, frame 20 →
  22 px outer, so mode 2 = centred on the edge.

## Colour bindings (32 bytes each)

`(→ ?, → palette colour name, u32 target, u32 0x3fff, 0)`;
`target = 0x1ffc0000 | pane index << 9 | property`.

| property | meaning | evidence |
|---|---|---|
| 0x5c | picture colour | track parts FgAccent / FgMain, end caps Bg (screenshot: cyan + light grey segments) |
| 0xa0 | border colour | frame border FgMain (white in the screenshot) |
| 0xe1, 0xe4 | text colours | "not inserted" FgInvalid (grey), sizes FgAccent |

Targets `0x0007ff7e` with a state index in the high word: per-state colours (to decode).

Palette colour names resolve through `Layout2/Palettes/{Black,White}.buip`
(stored as linear floats; converted to sRGB).

## Verification on the cursor and toggle layouts (2026-12-03)

Parsed with no format changes beyond the shape slots: `LCmnBtnPartsToggle`,
`LCmnBtnPartsCursor`, `…CursorInnerCursor`, `…CursorOuterCursor`, `…CursorLine`, `CmnCursor`.

- Shape node slots are fixed (not one per mask bit): +8 corners, +16 border, +40 drop shadow
  `(u32 mode, f32 size, f32 angle, f32 distance, …)` — toggle knob (2, 10, π/2, 1) is NS1's
  drop-shadow parameter set (angle straight down). The leading u64 (5 / 7) is a kind.
- Corners are per corner: the balloon tip has two square (r 0) and two round corners.
- Border modes seen: 2 (meter frame, inner cursor — centred on the edge) and 1 (the cursor
  ring `P_Cursor`, drawn around the button — presumably outside; to confirm).
- Colour property 0xca = shadow colour (always `ShadowBlack`); 0xa7 seen on the balloon.
- Size 0 × 0 on a picture = fill the parent (toggle tracks inside the 70 × 36 base).
- Group 5 = part panes (`L_`); the referenced layout's name follows the pane name in the
  string pool (`L_Cursor` → `LCmnBtnPartsCursorLine`). Group 9 = animation / state names
  (`KeySelect`, `KeyUnselect`, `KeyDecide`, `TouchSelect`, `Invalid`, `ActiveLoop` …).
- Records also refer to strings by small offsets into the string pool (e.g. 11939 → '4').

Values read (successor px; NS1 = ÷ 1.5):

| part | geometry | colours |
|---|---|---|
| toggle track | 70 × 36, radius 100 (round) | off FgInvalid, on BgAccent |
| toggle knob | 34 × 34 round, x −17 when off; shadow 10 / π/2 / 1 | FgKnob, ShadowBlack |
| cursor ring `P_Cursor` | radius 10, border mode 1 width 6, shadow 12 / π/2 / 2 | from material / animation (rainbow) |
| inner cursor `P_Fill` | radius 10, border 6 centred | fill BgSelect, border InnerCursor |
| outer cursor `P_Fill` | radius 11, border 7 centred | border Bg |

Open: the ring's material holds RGBA-like groups (1, .404, .404, 1), (0, 1, 1, 1),
(.0275, .416, 1, 1), (.106, 1, 1, 1) and a block (.0024, .117, .682, 8), (.46, 1, 1, 0) —
probably the rainbow's gradient stops / hue animation parameters; colour space and meaning
not established yet. Animations (keyframe arrays of frame / value pairs) not decoded yet.

## Animations (2026-12-03)

`buil.animations(d)` finds the animation group by shape (info nodes named like the group's
names). Info: +0 name, +8 → targets (+16 n), +24 → curves (+32 n), +88 loop flag,
+92 frame count. Target: +0 property path (string offset), +8 `0xffff0000 | index`, +12 kind.
Curve: → keys `(f32 start, f32 end, → frames[n], n)`, → values `(?, → floats[n], n)` —
values are (value, slope) pairs; a repeated frame time is a step.

Property path bytes `7f PP GG ID`: PP = pane index × 8 + 7 (`2f` → pane 5 `N_Knob`,
`37` / `3f` → panes 6 / 7, `0f` → pane 1 `P_Cursor`); GG = component (`20` shape corners,
`60` transform / colour); ID = property (`4a`–`4d` the four corner radii, `01` translate x,
`02` / `04` alpha-like).

Read so far:
- Cursor ring `BtnType*`: per-button-type corner radii (stepped): normal 10, inner cursor 14,
  news 20 / 4, reversed 2 / 16; `Limit*`: the "can't move further" nudge, x / y ±10 / ±8 then
  back over 12 frames.
- `ActiveLoop` (looping, 400 frames ≈ 6.7 s): a material value 8 → 0, a value 0 → 1 → 0, and a
  rotation 2π → 0 — the rainbow turns once around the ring per loop.
- Ring material: `ui` shader; a constant block whose first entry is the `Cursor` palette blue
  in linear light (0.0024, 0.117, 0.682 → sRGB 8, 96, 215) plus the animated value 8; colour
  groups (linear) → sRGB (255, 170, 170), (0, 255, 255), (46, 173, 255), (92, 255, 255).
  The screenshot ring at one instant reads violet (158, 134, 230), pink (240, 176, 193),
  blue (90, 148, 255), pale (174, 185, 241): the shader blends and turns these — the exact
  formula needs the shader or timed frames.
- Toggle `Check` / `Uncheck`: knob x −17 ↔ 17 over 2 frames plus the on / off fills' alpha.

## The cursor rainbow, measured (2026-12-03)

Ten successor screenshots of a resting cursor (Settings › Support, ring 476 × 125, border
6 px) were sampled along the middle of the ring and fitted (a development script, not part of this
repository). Models compared by mean colour error per sample:

| model | error |
|---|---|
| conic gradient, angle in screen space | 20.4 |
| linear gradient, rotating direction | 17.4 |
| **conic gradient, angle in the square-normalised rect** | **14.6** |

The fitted phases advance monotonically in shot order (309°, 347°, 22°, 48°, 85°, 98°, 142°,
176°, 221°, 250°), matching `ActiveLoop`'s steady 2π turn per 400 frames. Residual error is
JPEG and the ring's anti-aliased edge.

Colour around the ring (normalised angle, 0° = +x, y down; sRGB):

| angle | colour | | angle | colour |
|---|---|---|---|---|
| 0° | (167, 229, 252) pale cyan | | 180° | (250, 201, 214) pink |
| 30° | (182, 200, 252) | | 210° | (248, 199, 224) pink |
| 60° | (176, 144, 248) lavender | | 240° | (79, 138, 247) blue |
| 90° | (132, 132, 248) periwinkle | | 270° | (51, 134, 247) blue |
| 120° | (134, 137, 245) | | 300° | (77, 149, 251) |
| 150° | (198, 162, 233) | | 330° | (125, 188, 252) sky |

NS1 cannot run the
successor's shader; the closest NS1 form is the cursor's four vertex colours animated over a
400-frame loop, each corner taking the table's colour at its own angle minus the phase.

## Values measured from successor screenshots (2026-12-03)

| element | value |
|---|---|
| online green (dot, "Online: n", game title), light theme | #20B000 (32, 176, 0) — dark theme not measured yet |
| played-with card | date in a band across the card bottom (bottom corners follow the card), name and game title above; light theme dark-grey band / white text, dark theme light-grey band / dark text |
| footer divider | shown in System Settings, not on HOME |

The switch values (track 70 × 36, knob 34 with shadow 10 / π/2 / 1, colours FgInvalid /
BgAccent / FgKnob) are applied by `patches.toggle` `ns2_*` (NS1 px = successor px / 1.5).
