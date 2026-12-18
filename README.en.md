<div align="center">
  <h1>WoT D3DMetal Chassis Compatibility</h1>
  <p>
    <strong>World of Tanks chassis road-wheel workaround for macOS / CrossOver / D3DMetal</strong><br>
    <sub>An evidence-based diagnosis and client-specific build workflow for local coding agents</sub>
  </p>
  <p>
    <a href="#quick-start">Quick start</a> · <a href="#mechanism">Mechanism</a> · <a href="#compatibility">Compatibility</a> · <a href="#docs">Docs</a> · <a href="README.md">简体中文</a>
  </p>
</div>

> **Note**: This repository does not ship a universal patch or game assets. It provides failure evidence, verification steps and a manifest-based builder so a local coding agent with access to your game installation can produce a client-specific `.wotmod`.

Typical symptoms: when viewing a moving tank at close range, a row of road wheels detaches from the chassis and rotates around an incorrect pivot. The issue may disappear when the viewing distance changes.

<a name="quick-start"></a>
## Quick start: hand it to a local agent

Prepare a legitimately installed World of Tanks client, a coding agent that can access local files and run commands, and a replay moment that reproduces the issue. Give the repository URL and this prompt to Codex or another local agent:

```text
Read the README.md, AGENTS.md, AI_PROMPT.md and docs/ in this repository:
https://github.com/nukewarrior/wot-d3dmetal-chassis-compat

Inspect my local World of Tanks installation for the D3DMetal road-wheel issue and
build a client-specific .wotmod. First identify my region, exact version/build,
CrossOver/D3DMetal version, reproducible vehicle and active resources read-only.
Verify stream bounds and the BLENDWEIGHT layout; skip any resource you cannot confirm.
Start with a one-vehicle manifest and dry-run, confirm that only verified padding bytes
change, then build in a separate workspace. Do not install dependencies, modify original
files, upload assets or outputs, or install the mod or launch the game without my approval.
```

The agent needs local file access and command execution. A chat-only agent that can browse web pages cannot scan the game directory; it should first list the minimal metadata or samples it needs instead of claiming the analysis is complete.

The repository includes a [manifest-based builder](tools/README.md). It processes only verified staged resources and a local manifest; it does not parse game packages or discover resources. The builder itself reads and writes local files only and makes no network requests. Its tests use synthetic data, and the builder has not yet been loaded in a live client. Large builds split automatically into classic ZIP archives with ZIP64 disabled and a 1.8 GiB cap per part. Use the complete set reported by the tool and keep it separate from older builds.

<a name="mechanism"></a>
## Mechanism

| Item | Verified reference |
|---|---|
| Device / OS | Apple M5 / macOS 27.2.1 (26B131) |
| CrossOver / D3DMetal | Preview 20261211 / D3DMetal 4.0b4 |
| Graphics API | D3D11 / Feature Level 11_0 |
| Client | World of Tanks CN 2.4.2.1, build 1013 |
| Resources scanned | 6,761 chassis resources |
| Reference package | `local.d3dmetal_chassis_weights_1.0.0.wotmod`, 2.37 GiB (classic ZIP) |

The GPU capture and Metal intermediate code from this environment show:

- Vertex stride is 40 bytes.
- `BLENDINDICES` at offset 24 is read as `(2, 1, 0)`.
- `BLENDWEIGHT` at offset 28 is expected as `(2, 1)`, but D3DMetal 4.0b4 reads `(0, 1)`.
- The shader derives the third weight as `1 - x - y`. The weight bytes `00 00 FF 00` therefore become `(0, 0, 1)` instead of `(1, 0, 0)`, potentially attaching road-wheel vertices to the wrong bone.

For verified layouts, the reference workaround mirrors byte 2 into the unused byte 0 (zero-based offsets):

```text
Before: 00 00 FF 00
After:  FF 00 FF 00
```

The erroneous `(0, 1)` read path now returns the intended first two weight components. The original weight components, derived third weight, bone indices, bone matrices, shaders and animation logic are unchanged. See [docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md) for the full evidence.

<a name="compatibility"></a>
## Compatibility

| Client or backend | Status |
|---|---|
| CN 2.4.2.1 build 1013 | Reference package covers 6,761 layout-checked chassis resources; only the affected wheels were visually tested in one replay |
| CN 2.4.2.2 | 6,757 resources passed a local test when split into two classic ZIP archives; see [compatibility notes](docs/COMPATIBILITY.md) |
| Other CN builds | Unverified; rescan resources and vertex layouts after every update |
| EU / NA / ASIA and other regions | Unverified; matching version numbers still require resource-level verification |
| Other CrossOver / D3DMetal versions | Unverified; retest without the mod after upgrading |
| DXMT | Independent test passed 18/18; not the target of this workaround |

> **Upstream status**: The issue, analysis and standalone reproduction results have been reported to Apple and CodeWeavers. No upstream fix has been confirmed; this is a temporary workaround. After an official update, retest the same replay without the mod before retiring the local patch.

<a name="workflow"></a>
## Build, verify and install

1. Inspect a legitimately installed client read-only; record the region, exact build, renderer, reproducible vehicle and active resources.
2. Prove eligibility from section tables, vertex declarations and weight semantics; skip and report anything uncertain.
3. Stage only verified resources, create a manifest per [tools/README.md](tools/README.md), and run `--dry-run` on one vehicle first.
4. After checking paths, hashes, stream ranges and expected byte changes, build `.wotmod` outside the stage and game directories. The output should contain only the required vehicle geometry resources.
5. Do not install the mod or launch the game without explicit user approval. After confirming the client's `mods/<version>/` directory, install the complete set of parts together, do not overwrite existing mods, and compare the same replay with and without the mod.
6. Keep originals; exit the game and remove all parts from this build to roll back. Re-analyze after a client update instead of reusing an old build.

See [docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md) and [docs/TESTING.md](docs/TESTING.md) for detailed steps and checks.

<a name="privacy"></a>
## Scope, privacy and compliance

- The reference package is a custom client-resource override and has not been reviewed by Wargaming. Check the target server's current mod rules before use; when rules are unclear, use local replays only and do not use it in online matches.
- Build locally from a legitimately installed client; do not bypass anti-cheat or alter visibility, match information or game logic.
- Do not upload game models, textures, audio, game packages, GPU captures, replays, logs, generated packages, real asset hash manifests, machine paths, account details or credentials.
- This project is not affiliated with or officially connected to Wargaming, Apple or CodeWeavers.
- The repository currently declares no software license. Do not assume its contents are licensed for redistribution. Game assets remain with their respective owners.

<a name="development"></a>
## Development and testing

The builder uses only the Python 3.9+ standard library. Run the synthetic-data tests with:

```bash
python3 -m unittest discover -s tests -v
```

<a name="docs"></a>
## Documentation

- Start and workflow: [AI_PROMPT.md](AI_PROMPT.md), [docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md), [tools/README.md](tools/README.md)
- Evidence and verification: [docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md), [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md), [docs/TESTING.md](docs/TESTING.md)
- Agent and legal boundaries: [AGENTS.md](AGENTS.md), [docs/PRIVACY_AND_LEGAL.md](docs/PRIVACY_AND_LEGAL.md)
