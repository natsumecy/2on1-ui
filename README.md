# 2on1 UI

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-dark.png">
  <img alt="2on1 UI" src="docs/cover-light.png">
</picture>

> **Free and open source.** 2on1 UI and 2on1 Installer are free, and the only official source is
> GitHub ([2on1-ui](https://github.com/natsumecy/2on1-ui), [2on1-installer](https://github.com/natsumecy/2on1-installer/releases)).
> If you paid for them, or got them in a paid pack or subscription, you were scammed.
>
> 本项目完全免费、开源，唯一官方渠道是 GitHub。如果你是花钱买到的（包括付费整合包、付费订阅），说明你被骗了。

[![CI](https://github.com/natsumecy/2on1-ui/actions/workflows/ci.yml/badge.svg)](https://github.com/natsumecy/2on1-ui/actions/workflows/ci.yml)

Next-gen system UI, running on first-gen hardware.
让一代主机用上二代的系统界面。

2on1 UI is a toolkit that rebuilds the system interface of a first-generation
console in the visual language of its successor: navigation icons and their
press animations, focus rings, cards, toggles, dialogs, the notification
pop-up, the lock screen, system sounds and more. It works by patching the
system applet files from **your own** console (and, optionally, a few files from
**your own** copy of the successor's system titles). The repository contains
code and original artwork only; everything else comes from your dumps at build
time.

> **Easiest way: [2on1 Installer](https://github.com/natsumecy/2on1-installer).** A homebrew app
> that builds 2on1 UI on the console from its own system files and installs it, no PC needed.
> This toolkit is for building and customising on a PC.

> Status: early development. **Tested on firmware 23.5.0** (23.6.0's system files are
> identical, so it works there too). On any other version, build and test it yourself
> (`python -m twoonone check` lists the files that differ from 23.5.0); other versions are not
> supported and the project will not be updated for them.

> **Not related to NXThemes Installer.** 2on1 UI is an independent project. It has
> nothing to do with NXThemes Installer or any other theme tool, and it is not built
> on them. Because both write the same system files, **do not mix them**: remove other
> themes before installing 2on1 UI, and remove 2on1 UI before applying a theme with
> another tool.
>
> 本项目与 NXThemes Installer 及其他主题工具无关，也不基于它们制作。两者会改写同一批系统文件，
> **请勿混用**：安装 2on1 UI 前先移除其他主题；要用其他工具装主题，请先移除 2on1 UI。

> **Scope: the interface only.** 2on1 UI changes how the system screens look, and nothing else. It
> does not touch online services, accounts, network settings or the eShop, and it will not add
> support for, integrate with or ship branding of any third-party online service or replacement
> network. Pull requests that do so will be closed; forks are welcome to do it under their own name.
>
> 2on1 UI 只改系统界面的外观，不涉及联网服务、账号、网络设置或 eShop，也不会支持、集成任何第三方联网服务或替代网络，
> 或加入它们的标志。此类 PR 会被关闭；如有需要，请以 fork 的名义自行发布。

Both system themes, light and dark, are fully supported: every recoloured element
follows the console's theme setting.

## What you need

- Python 3.11+ and `pip install .` (installs `numpy` and `Pillow`), or
  `pip install ".[decode]"` to also read the successor's files (`texture2ddecoder`, `zstandard`).
- **First-generation stock files**, dumped from your console (e.g. with
  nxdumptool) and laid out as `<title id>/romfs/<path on the console>`:

  | Title | Program | Files |
  | --- | --- | --- |
  | `0100000000001000` | HOME menu (qlaunch) | `romfs/lyt/*.szs`, `romfs/sound/qlaunch.bfsar` |
  | `0100000000001002` `…1003` `…1004` `…1005` `…1006` `…1007` `…1008` `…1009` `…100D` `…1012` `…1013` | system applets (controllers, data management, settings, user select, keyboard, album, My Page …) | `romfs/lyt/*.szs` and a few sound files |
  | `010000000000100C` | overlay (notifications, quick settings) | `romfs/lyt/*.szs`, `romfs/sound/*.raw` |
  | `010000000000081E` | system data | `romfs/lyt/ColorTable` |

  The exact list, with the SHA-1 of the tested firmware, is
  [`twoonone/targets.json`](twoonone/targets.json).

That is all 2on1 UI needs: layouts, corners, colours, cursors, dialogs, the lock
screen, notifications and the All Software button all change; the navigation and
screen-header icons, the game card icon, the clock / battery digits and the sounds
stay those of your console.

### Advanced: your own successor files (optional)

If you also own the successor console and dump its system titles yourself, the build
can use four of its files for further customisation: the successor's navigation and
screen-header icons with their press animations, the physical game card icon beside
the game title, the clock / battery digits, and the system sounds. They are Nintendo's
files and this project does not provide them. Give the extracted RomFS folders with
`--ns2` (any folder structure; it is searched; the files are used as they are, still
`.zs` compressed, about 2.3 MB):

| Title | Program | File (in its RomFS) | Used for |
| --- | --- | --- | --- |
| `0400000000001000` | System (HOME) | `Font2/Font.Nin_Ounce_NVN2.bfarc.zs` | clock / battery digits |
| `0400000000001000` | System (HOME) | `UI/Layout2Archive/Boot.SystemApplet.500.Nin_Ounce_NVN2.blarc.zs` | navigation and game card icons |
| `0400000000001000` | System (HOME) | `Sound/Resource/Static.SystemApplet.500.bars.zs` | HOME / My Page sounds |
| `040000000000100C` | Overlay | `Sound/Resource/Static.OverlayApplet.500.bars.zs` | notification / quick settings sounds |

**On the console ([2on1 Installer](https://github.com/natsumecy/2on1-installer)):** copy the same
four files, with the names above and still `.zs` compressed, directly into `sdmc:/switch/2on1/ns2/` (no
subfolders). The installer checks them and then shows extra rows for these parts, applied to the
screens you choose.

## Build

```sh
python -m twoonone check --ns1 path/to/ns1-dump          # compare with the tested firmware
python -m twoonone build --ns1 path/to/ns1-dump --out build
python -m twoonone build --ns1 path/to/ns1-dump --ns2 path/to/ns2-dump --out build   # with your successor files
```

Copy `build/atmosphere` to the root of the SD card and reboot. Replacing these
files while HOME is running can freeze it: always reboot before looking at the
result. The output is for your own console; do not redistribute it.

`python -m twoonone inputs --ns2 … --out …` only extracts the successor files
the build uses, if you want to look at them.

## Tests

```sh
pip install ".[decode,dev]"
ruff check . && python -m pytest tests
```

GitHub Actions runs the same on every push and pull request (Python 3.11–3.13), and fails if any
file in a console format (archives, layouts, textures, sounds, fonts) is ever committed.

`tests/test_units.py` needs nothing else. `tests/test_with_dumps.py` runs on
your dumps when `TWOONONE_NS1` and `TWOONONE_NS2` are set (and compares with a
release zip given as `TWOONONE_EXPECT`); it is skipped otherwise.

## Layout

| Path | Contents |
| --- | --- |
| `twoonone/formats/` | Readers and writers for the archive, layout, animation, texture and audio formats the patches touch |
| `twoonone/patches/` | UI patches, one module per feature |
| `twoonone/recipe.py` | The look as an ordered list of steps over all archives |
| `twoonone/ns2inputs.py` | Finds and decodes the successor files the build uses |
| `twoonone/assets/` | Original artwork (battery, toast atlas, cursor ring, digit corrections) |
| `docs/` | Technical notes: [architecture](docs/ARCHITECTURE.md), [measurements of the successor's UI](docs/NS2-LAYOUT.md) |

## Copyright and content

- This repository contains **only original code and original artwork** created
  for this project, under the MIT License.
- It does **not** contain, and must never contain, any firmware, system files,
  fonts, textures, layouts, sounds or other content owned by Nintendo or by
  third-party theme authors. The HUD digits are drawn at build time from the
  successor font in your dump; the repository keeps only our per-pixel
  adjustments to them.
- The tools read files you supply from devices you own and write the patched
  result locally for your own use. Generated output must not be redistributed.
- This project is not affiliated with, endorsed by or sponsored by Nintendo.
  All trademarks belong to their respective owners.

## Credits

- Thanks to 761699368 (moderator, tekqart forum) and haydn213 for their help
  with testing.
- The anchor colours of the rotating cursor gradient follow the Switch 2 cursor
  colours of [Ultrahand / libultrahand](https://github.com/ppkantorski/libultrahand)
  by ppkantorski (colour values only; no code is used).

## License

MIT — see [LICENSE](LICENSE). Cover drawn by `tools/make_cover.py` in
[2on1-installer](https://github.com/natsumecy/2on1-installer) (font: Archivo, SIL OFL).
