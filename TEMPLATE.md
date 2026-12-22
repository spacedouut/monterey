# A new headset from this template

**TL;DR.** An owner creates `overpressure/<codename>` from this template; its team runs
`python scripts/new-headset.py <codename> "<Name>" "<SoC>"` once, commits, and has a headset that loads in
overpressure, passes its CI and offers one step. Everything after that is the headset's own work. This file and
the script go with the first commit.

## What it holds

| File | What it is |
| --- | --- |
| `headset.json` | codename, name, version (`2026.11.0.dev0`, a calendar version: [docs/develop/releasing.md](docs/develop/releasing.md)), the headset interface it is made for (`2.0`: overpressure's recovery and its installed system run on overpressure's [headset runtime](https://github.com/overpressure/overpressure/blob/main/docs/internals/runtime.md)), and its flavours, the systems its install can build (`steamos`; with a second one, the install asks which: [flavours](https://github.com/overpressure/overpressure/blob/main/docs/develop/adding-a-headset.md#flavours)) |
| `tooling/__init__.py`, `tooling/development/devloop.py` | `HEADSET`: one command (`dev status`) and two window steps (the host tools, *Status*); its tooling in folders by role, as the PICO 4's |
| `tooling/localconfig.py`, `env.example` | its `.env` settings: overpressure's `DeviceSettings` with its own key prefix |
| `tooling/doctor.py` | its checks for `overpressure doctor`, from the shared ones |
| `tests/` | host tests of the above, in the same folders |
| `README.md` | the owners' page, in the [headset README template](https://github.com/overpressure/overpressure/blob/main/docs/reference/headset-readme-template.md)'s form, every row ❔ |
| `AGENTS.md`, `CLAUDE.md` | the guide for coding agents and developers: what the headset is, its commands, layout, hard rules and hardware workflow, with links into `docs/`; `CLAUDE.md` is a symbolic link to it |
| `docs/` | the documents, in the four parts of every overpressure repository: `use/` (owners), `internals/` (how it works), `develop/` (contributors: [the repository](docs/develop/layout.md), [working on the headset](docs/develop/hardware.md), [releasing](docs/develop/releasing.md)), `reference/` (facts to look up); [docs/README.md](docs/README.md) indexes the parts and each folder's `README.md` its documents, with `{{...}}` rows where there are none yet |
| `.github/` | CI against overpressure's `main` through its shared [headset-ci.yml](https://github.com/overpressure/overpressure/blob/main/.github/workflows/headset-ci.yml) (tests on Windows, Linux and macOS, ruff, ty, the docs and README check, the private-data scan, shellcheck, actionlint), the release on a tag through its [headset-release.yml](https://github.com/overpressure/overpressure/blob/main/.github/workflows/headset-release.yml), issue forms, the pull request template, CODEOWNERS |
| `.gitattributes`, `.editorconfig`, `.gitignore`, `cliff.toml`, `LICENSE` | line endings and `headset.json`'s `export-subst`, the changelog's setup, the Unlicense |

## Steps

1. **An owner** creates `overpressure/<codename>` from this template (*Use this template*), the team
   `<codename>` with *maintain* on it, and its rulesets
   ([GOVERNANCE.md](https://github.com/overpressure/.github/blob/main/GOVERNANCE.md)).
2. **The team**, in an overpressure checkout:

   ```sh
   git clone https://github.com/overpressure/<codename> devices/<codename>
   python devices/<codename>/scripts/new-headset.py <codename> "<Name>" "<SoC>"
   overpressure devices
   python -m unittest discover -t . -s devices/<codename>/tests
   ```

   `<codename>` is the vendor's internal name for the headset, lowercase, a Python identifier. Then commit on a
   branch and open the first pull request: CI runs.
3. **From there** the headset follows
   [docs/develop/adding-a-headset.md](https://github.com/overpressure/overpressure/blob/main/docs/develop/adding-a-headset.md):
   its own commands and steps, the installer, the backup, its kernel layer in overpressure/linux and its packages
   in overpressure/packages (each by pull request there), its README rows as results come in, and its first beta.
   Its documents go into the part of `docs/` for their reader, each listed in that folder's `README.md`; a part
   without documents is deleted with its row in `docs/README.md`, and comes back with its first document.
