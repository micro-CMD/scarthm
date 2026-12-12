# scarthm

A four-lane falling-note rhythm game built with Scratch blocks and runs in
[TurboWarp](https://turbowarp.org/).

**Play in the browser:** https://micro-CMD.github.io/scarthm/

## Builds

| File | Description |
| --- | --- |
| `scarthm.sb3` | Extension build using `scarthmWheel`, `scarthmCrypto` and `scarthmAudio` |
| `scarthm_concept.sb3` | Concept build with **zero extensions**, pure native blocks |

The concept build is generated from the extension build by
`tools/build_concept.py`, so gameplay scripts stay in sync. Settings codes are
not interchangeable:

- Extension build: encrypted `SC2!` format, copied to the clipboard on export
- Concept build: plain `SC1|v1|offset|speed|music|sfx|k1|k2|k3|k4`, shown in
  the `设置码` monitor at the top (vanilla Scratch cannot touch the clipboard)

## Charts

| Song | Notes | Max score |
| --- | --- | --- |
| CF | 868 | 1,000,000 |
| YX | 1263 | 1,000,000 |
| NUL | 1050 | 1,000,000 |
| RIP | 1156 | 1,000,000 |

Charts are stored as comma-separated step grids in the `<song>_chart-text`
variables. See [`docs/chart-format.md`](docs/chart-format.md) for the format.

## Gameplay and results

- Four judgements (Perfect / Good / Bad / Miss) with combo and max combo
- AP / FC indicator
- Result screen: accuracy, S/A/B/C/D rank, judgement breakdown, max combo
- Session best score per song with a NEW-record marker, shown as `BEST` on each song-select card
- Judgement offset, scroll speed, music / SFX volume
- Custom keybinds for all four lanes
- Judgement-offset calibration wizard
- Settings-code import / export

Scratch has no native persistent storage, so best scores last for the current
session only.

## Development

```bash
python tools/build_concept.py   # regenerate the 0-extension concept build
python tools/verify_project.py  # note counts, layout, settings codes, extensions
```

CI (`.github/workflows/build.yml`) rebuilds the concept build on every push and
runs the regression checks. Pushing a `v*` tag publishes a release with both
`.sb3` files. The web preview lives in `docs/` and is served by GitHub Pages.

## Notes

`.sb3` is the Scratch 3 project format; open it in TurboWarp or Scratch 3.
Historical builds live in `history/` and are not part of the current release.
