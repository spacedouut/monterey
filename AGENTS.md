# AGENTS.md

**Meta Quest 1** (`monterey`, Snapdragon 835 (APQ8998)) gets Linux and a SteamOS-compatible system from
[overpressure](https://github.com/overpressure/overpressure), on Valve's Steam Frame kernel. This repository is its
module, with its own releases: the host tooling overpressure loads for it, its tests and its documents. It is
dropped into `devices/monterey/` of an overpressure checkout. Meta Quest 1 is in development, with nothing to
install yet; each feature's status is in [README.md](README.md), what comes next in this repository's GitHub
issues.

The project's rules for issues, documents, code and changes:
[conventions](https://github.com/overpressure/overpressure/blob/main/docs/develop/conventions.md). Who reviews and
releases what: [GOVERNANCE.md](https://github.com/overpressure/.github/blob/main/GOVERNANCE.md).

## Setup and commands

An overpressure checkout set up for development
([setting up](https://github.com/overpressure/overpressure/blob/main/docs/develop/setup.md)), with this repository
cloned into it; every command runs from the overpressure checkout's root:

```sh
git clone https://github.com/spacedouut/monterey devices/monterey   # once; headset add never replaces it
uv run python -m unittest discover -t . -s devices/monterey/tests     # host tests, seconds, no hardware
uv run ruff format --check devices/monterey && uv run ruff check devices/monterey && uv run ty check devices/monterey
python scripts/check-docs.py --repo devices/monterey                  # links, the README, AGENTS.md
python scripts/check-private.py --repo devices/monterey --history     # identifiers and vendor data, in every commit
uv run overpressure devices                                             # it loads, or why not
uv run overpressure --device monterey steps                            # its steps and their command lines
uv run overpressure --device monterey dev status                       # what this computer sees of the headset
```

Commands that touch the headset ask to accept a disclaimer first: in unattended runs pass `--accept-disclaimer`.

## Layout

- `headset.json`: codename, name, version, the headset interface it was made for (`api`) and its flavours.
- `tooling/`: the host tooling, `HEADSET` in `__init__.py`, in folders by role; `tests/`: its host tests, in the
  same folders. `.github/`: CI and the release workflow.
- `docs/`: [use](docs/use/README.md), [internals](docs/internals/README.md), [develop](docs/develop/README.md),
  [reference](docs/reference/README.md).
- Private and generated, ignored, at the overpressure checkout's root: `backup/monterey/`, `assets/monterey/`,
  `cache/`, `out/`, `.env`.

Each file and folder, and where new code goes: [the repository](docs/develop/layout.md).

## Hard rules

- **Private data.** Never commit or pass on device data or vendor files: the ignored folders above stay private.
  No device serials or similar identifiers in code or documents; they belong in `.env`.
- **Hardware needs a recoverable path.** Before anything writes to the headset, a verified backup exists and the
  way back to stock is known to work. Ask before the first flash or low-level action of a session. Name here what
  must never be written on Meta Quest 1, and what crashes its kernel, as it is found.
- **One build at a time:** builds share their build roots and caches.
- **overpressure only through its interface:** the tooling and its tests import overpressure only through
  `overpressure.api.v2`, never its app or command line.

## Hardware workflow

Status reads Android properties or boot menu variables. The Linux test image uses a separate USB serial
console. Keep the 4.4 reference headset unchanged. See [working on the headset](docs/develop/hardware.md).

## Testing policy

Tests are a maintenance liability unless they provide meaningful regression protection.

- Write the minimum number of tests necessary to verify meaningful behavior.
- Test behavior and contracts, not implementation details.
- Do not test static text, labels, constants, styling, or hardcoded configuration unless explicitly required by a
  specification.
- Do not write tests asserting the absence of intentionally removed features, files, functions, or fields unless
  their absence is an active security or compatibility requirement.
- Remove obsolete tests when their corresponding functionality is intentionally removed.
- Do not test private helpers, trivial getters, or framework functionality without a concrete reason.
- Do not duplicate coverage already provided by existing tests.
- Do not reproduce production logic inside test assertions.
- Do not add tests solely to increase coverage metrics.
- Prefer extending or consolidating existing tests over creating new ones.
- Never remove or weaken tests merely to make a failing build pass.

Before adding a test, answer:

1. What concrete regression would this test detect?
2. Would this regression matter to a user or system consumer?
3. Is this behavior already covered?
4. Would the test survive a behavior-preserving refactor?

If a test cannot be justified, do not write it. Adding zero tests is an acceptable outcome. Before completing a task,
review all new and modified tests and remove unnecessary, redundant, brittle, or obsolete assertions.

## Changes

A branch and a pull request against `main`, titled as a conventional commit; merged by rebase or squash once `ci`
passes and the code owners approved
([conventions](https://github.com/overpressure/overpressure/blob/main/docs/develop/conventions.md#changes)). A
change overpressure needs too lands there first. CI runs this repository against overpressure's `main`. When a
result changes, change its row in the README. Releasing: [docs/develop/releasing.md](docs/develop/releasing.md).
