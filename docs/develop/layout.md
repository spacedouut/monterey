# The repository

**TL;DR.** This repository is Meta Quest 1's module for overpressure, dropped into `devices/monterey/` of an
overpressure checkout. `headset.json` names it; `tooling/` holds its host tooling with `HEADSET`, in folders by
role as the PICO 4's; `tests/` its host tests in the same folders; its private files stay in its own folders of the
overpressure checkout. Paths here are relative to this repository; commands run from the overpressure checkout's
root.

## Files and folders

- `headset.json`: codename, name, version, the headset interface it was made for (`api`), and its flavours, the
  systems its install can build (`steamos` alone, so the install asks nothing about it:
  [flavours](https://github.com/overpressure/overpressure/blob/main/docs/develop/adding-a-headset.md#flavours));
  a release zip carries its commit and date.
- `tooling/`: the host tooling, reached as `overpressure --device monterey COMMAND`, in folders by role as the
  PICO 4's ([its layout](https://github.com/overpressure/phoenix/blob/main/AGENTS.md#layout)). `__init__.py` holds
  `HEADSET` (its commands, the window's steps, its doctor checks), beside `localconfig.py` (its settings: the
  defaults, what the installer records, a developer's `.env` overrides with `MONTEREY_` keys, `env.example`) and
  `doctor.py` (host checks) and `status.py` (USB identification). `development/`: `devloop.py` the development commands (`dev`).
- `tooling/installer/` checks the fastboot target, runs the USB reader and saves the capture.
  `tooling/stock/` validates the settings and extracts files from the saved partition images.
- `reader/` builds the temporary Linux image. The host and image share the partition map in `layout.txt`.
- `tests/`: host tests, no hardware, in the same folders as the code they test.
- `docs/`: its documents, in the four parts of every overpressure repository ([docs/README.md](../README.md)).
  `README.md` is the owners' overview, in overpressure's
  [headset README template](https://github.com/overpressure/overpressure/blob/main/docs/reference/headset-readme-template.md)'s
  form.
- `.github/`: CI against overpressure's `main` and the release workflow, issue forms, the pull request template,
  CODEOWNERS.

## Where new code goes

The installer's plans and the look at the headset go into `tooling/installer/`, what comes from the stock system
into `tooling/stock/`, development commands into `tooling/development/`. A command's module is named within the
package, dotted in a folder (`development.devloop`). The tooling and its tests import overpressure only through
`overpressure.api.v2`, and never its app or command line.

## Private files

Private and generated, ignored, at the overpressure checkout's root: `backup/monterey/` (its identity and
backups), `assets/monterey/` (its loader and other private files), `cache/`, `out/`, `.env`. Its own folders
under `backup/` and `assets/` let other headsets share the computer (`CODENAME`).
