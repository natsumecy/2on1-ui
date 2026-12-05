# Architecture

2on1 UI started as a personal prototype (about 140 one-off scripts that
patched the previous release) and is now a reproducible toolkit: every build
step runs on `twoonone.formats` and `twoonone.patches`, from the user's own
dumps only.

## Layers

1. **`twoonone.formats`** — readers/writers for every format a patch touches.
   Writing back an unchanged file gives the same bytes (`tests/test_with_dumps.py`).
2. **`twoonone.patches`** — one module per feature: accent colours (`accent`),
   cursor (`cursor`), switches (`toggle`), navigation icons, animations and
   rings (`home_nav`, `navanim/`, `nav_rings`, ...), lock screen (`lock/`),
   MyPage (`mypage`), HUD clock / battery (`hud`), controller battery
   (`controller_battery`), user select (`user_select`), album (`album`), Mii
   Maker (`mii`), sounds (`sounds`). A patch is a function over the
   `{path: bytes}` of one archive (a layout, an animation or a texture
   container).
3. **`twoonone.recipe`** — the look as an ordered list of steps built from the
   patches, each a function over all archives. Steps live in modules by the
   part of the UI they change (`home`, `lock`, `applets`, `colours`,
   `dialogs`, `overlay`, `cursors`); `order.py` is the only place that fixes
   their order, and each step's docstring starts with the release it came
   from. `rules.pre` holds the rules applied to stock first; `files` makes the
   sound archives and the Mii Maker layout package from their stock files.
4. **`twoonone.build`** — runs `recipe.pre` and `recipe.STEPS` over the user's own
   stock archives (`<tid>/romfs/...`, listed in `twoonone/targets.json` with the
   SHA-1 of the tested firmware) and writes an `atmosphere/` folder locally.
   Every archive is built from stock by code alone.
5. **`twoonone.ns2inputs`** — finds the successor files the build needs in the
   user's dump and writes the inputs folder:
   - `ns2-font/Font.Nin_Ounce_NVN2.bfarc.zs` — the HUD digits are drawn with
     its jet_hud font;
   - `snd/Static.SystemApplet.500.bars`, `snd/Static.OverlayApplet.500.bars` —
     the successor's sounds (decompressed from `.bars.zs`);
   - `ns2-nav/png/Icon80*_A.png` — the nav icons, decoded from
     `Boot.SystemApplet.500.Nin_Ounce_NVN2.blarc.zs` (the successor's BNTX
     uses a different GOB bit order; channel mapping applied). Nav, header and
     NSO icon alphas are rendered from them per build.
6. **`python -m twoonone`** — `check`, `inputs` and `build` commands.

   Our own assets (`twoonone/assets/`): battery outline / bolt / gauge drawings, the
   pop-up plate atlas (its plate and edge cells redrawn per build), the overlay cursor
   ring, and the HUD digit corrections (our digit shapes minus the jet_hud rendering — no
   glyph outlines).

## Rules learned on hardware

- Shape parameters (`S_RoundRadius`, borders, shadows) live in `usd1`. Radii
  larger than half a pane are clamped for the cursor but **not** for ordinary
  shape panes, which then draw as rounded squares.
- The radius is computed from UVs: never round a pane whose UVs span more than 0..1.
- Palette bindings (`C_W`, `C_B`) replace the material white/black channels;
  vertex colours and textures still multiply. Part overrides (`prt1`) carry
  their own bindings.
- The quick-settings program uses an older shader set and ignores
  `S_RoundRadius`; round shapes there must come from textures.
- The HOME program has a tight memory budget: grow its textures only when a
  texture of the same size is freed.
- Sound archives must keep their exact size.
- `C_W` / `C_B` hold up to four palette ids; `C_Id` picks which one is used. Animations
  switch states by animating `C_Id` (FLEU curves on user data), e.g. a nav button's
  subtitle uses slot 0 unfocused, 1 focused, 2 for a state the program chooses.
  Id 0 means "no binding": the material colour (times vertex colours) is drawn.
- A part instance can override a pane of its part with a whole pane block (its own
  vertex colours and a material of the *outer* layout) and its own user data. Colours
  that look baked into a shared part (HOME avatar online count, My Page "Online: n")
  are often in these overrides, not in the part layout.
- Shape colours: the border colour is the `C_W` colour times `S_BorderColor0`, the border
  opacity follows the material white alpha, and a material whose texture has alpha 0
  draws a clear fill (only the border / shadow show).
- Animations bound to a group (`pat1` group list) only drive the panes in that group:
  a new curve for another pane is silently ignored until the pane joins the group.
- Check the pane alpha of any pane used as a template: several stock panes start at
  alpha 0 and are shown by an animation (`N_Loading`, `P_BgAll`); a copy keeps alpha 0.
- Shared screens cannot always be told apart: qlaunch's footer is identical on HOME and
  in System Settings (same background type, same entrance animation), so a
  settings-only footer divider is drawn by the settings' own header layout instead.
- Overlay program (notification pop-up, measured with a capture card): texture alpha is drawn
  as is (linear, no sRGB curve); the pop-up's code multiplies `P_Base` and its children by about
  0.76 (`G_BaseAlpha`); `OvnBaseNml_BaseSize` sets `P_Base` 420, 330 or 364 wide by pop-up kind;
  docked, the overlay is drawn at 720p and scaled 1.5x, so a 1 px line shows ~2 px wide.
- A child pane is placed from its parent's anchor point (the parent's origin flags), not from
  the parent's centre: under a pane anchored at its top edge, a centred child sits half its
  height too high.
- Two textured layers each blended with their own coverage double-count shared partial pixels
  (a plate under an edge drawn darker at the corners); thin the lower layer by the upper's
  coverage.
