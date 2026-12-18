# WoT D3DMetal Chassis Compatibility

<p align="center">
  <strong>English</strong> · <a href="README.md">简体中文</a>
</p>

<p align="center">
  <a href="AI_PROMPT.md">Copyable AI prompt / 可直接复制的中英文提示词</a>
</p>

This repository documents a client-specific workaround for the World of Tanks road-wheel skinning issue observed on macOS through CrossOver with the D3DMetal graphics backend.

Typical symptoms: when viewing a moving tank at close range, a row of road wheels detaches from the chassis and rotates around an incorrect pivot. The issue may disappear when the viewing distance changes.

> **This is an AI-agent-oriented repair guide and reproducible workflow, not a universal binary patch.**
>
> Give this repository URL to Codex or another local coding agent with access to your game installation. The agent should inspect your own client resources, verify whether the same issue exists, and build a client-specific `.wotmod`. This repository does not distribute game assets or promise that one patch works across all regions or versions.

## Quick start: give this repository to an AI agent

Give the repository URL and this prompt to Codex or another local coding agent:

```text
https://github.com/nukewarrior/wot-d3dmetal-chassis-compat

Read this repository's README.md, AGENTS.md, AI_PROMPT.md and docs/.
Inspect my local World of Tanks client, identify its region, exact version/build
and chassis resource layout. Verify whether the D3DMetal BLENDWEIGHT channel
mapping issue documented here is present before proposing a fix. Do not blindly
reuse a patch from another region or build. Do not modify original game files
or upload game assets. Generate a client-specific .wotmod only after validating
the affected resources and layout.
```

The agent must be able to access local game files and run the required analysis/build commands. A chat-only agent that can browse web pages cannot scan a local installation. In that case, it should explain what non-copyright-sensitive metadata or small samples are needed instead of claiming to have completed the analysis.

The repository includes a [manifest-based builder](tools/README.md). A local agent must verify the resources and vertex layout and create a manifest before using it. The builder has passed synthetic-data tests; it has not been tested against a live client and does not discover game resources automatically.

**Large builds split automatically.** The builder disables ZIP64 and caps each archive at 1.8 GiB. Install and remove all listed files together. Keep older builds separate.

## Verified technical reference

| Item | Verified environment |
|---|---|
| Device | Apple M5 |
| macOS | 27.2.1 (26B131) |
| CrossOver | Preview 20261211 |
| Graphics backend | D3DMetal 4.0b4 |
| Graphics API | D3D11 / Feature Level 11_0 |
| Game client | World of Tanks CN 2.4.2.1, build 1013 |
| Resources scanned | 6,761 chassis resources |
| Reference package | `local.d3dmetal_chassis_weights_1.0.0.wotmod` |
| Reference package size | 2.37 GiB (classic ZIP) |

### Confirmed failure mechanism

In the GPU capture and Metal intermediate code from the reference environment:

- Vertex stride: 40 bytes.
- `BLENDINDICES` at byte offset 24, read with channel mapping `(2, 1, 0)`.
- `BLENDWEIGHT` at byte offset 28, read by D3DMetal with mapping `(0, 1)`, while the inspected resource layout requires `(2, 1)`.
- The third weight is derived by the shader as `1 - x - y`.

For example, the weight bytes `00 00 FF 00` are incorrectly read as `(0, 0, 1)` instead of `(1, 0, 0)`.

The reference workaround mirrors byte 2 into the unused byte 0 (zero-based offsets) of the confirmed weight field:

```text
Before: 00 00 FF 00
After:  FF 00 FF 00
```

This preserves the original weight byte while making the current incorrect `(0, 1)` read path produce the intended first two weight components. It does not modify bone indices, bone matrices, shaders or animation logic.

See [docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md) for details.

## Upstream bug reports

This D3DMetal rendering issue has been reported to Apple and CodeWeavers, including an analysis of the issue and standalone reproduction results.

An upstream fix has not yet been confirmed. This project provides a temporary compatibility workaround. Once an upstream fix becomes available, retest without the mod before deciding whether to retire the local patch.

## Compatibility status

| Client | Status |
|---|---|
| CN 2.4.2.1 build 1013 | Reference package covers 6,761 resources that passed layout checks; only the affected wheels in one replay were visually tested |
| CN 2.4.2.2 | A local test passed with 6,757 resources across two classic ZIP archives. See [compatibility notes](docs/COMPATIBILITY.md). |
| Other CN builds | Unverified; resources must be rescanned |
| EU / NA / ASIA and other regions | Unverified; matching version numbers do not prove identical resources |
| Other CrossOver / D3DMetal versions | Unverified |
| DXMT | Not the target of this workaround; first check whether the same issue exists |

Every game update, region change or resource-layout change requires a new analysis. Matching version strings do not prove that resource bytes are identical.

## Build and installation principles

1. Read resources from the user's own legitimate local client; keep original game files read-only.
2. Identify the resource container, model path, vertex stream and declaration before deciding whether a resource qualifies.
3. Modify only chassis resources whose layout and semantics have been verified. Skip and report anything uncertain.
4. Produce a client-specific `.wotmod` containing only the necessary resource overrides.
5. Build and validate in a separate working directory. Do not install or enable the mod without the user's explicit permission.
6. Use the same battle replay or a reproducible test to verify wheel positions, rotation animations and nearby vehicles.
7. Preserve originals and provide disable/rollback instructions.

See [AGENTS.md](AGENTS.md), [docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md) and [docs/TESTING.md](docs/TESTING.md).

## Important notes

- The reference workaround is a custom client-resource override and has **not been reviewed or endorsed by Wargaming**. This repository does not guarantee compliance with every regional mod policy or zero account risk.
- Do not upload game models, textures, audio, game packages, GPU captures or generated multi-gigabyte mods to this repository or public file hosts.
- Do not submit local game paths, account information, credentials or private logs in Issues or Pull Requests.
- This project is not affiliated with or officially connected to Wargaming, Apple or CodeWeavers.
- This repository currently has no software license. Do not assume its contents are licensed for redistribution. Game assets remain the property of their respective owners.

## Documentation

- [AGENTS.md](AGENTS.md): Rules for Codex and other local coding agents
- [AI_PROMPT.md](AI_PROMPT.md): Copyable task prompts in Chinese and English
- [docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md): GPU capture, vertex attributes and workaround details
- [docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md): End-to-end workflow from local client to mod
- [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md): Region, client and graphics-backend compatibility
- [docs/TESTING.md](docs/TESTING.md): Static validation, replay testing and rollback
- [docs/PRIVACY_AND_LEGAL.md](docs/PRIVACY_AND_LEGAL.md): Game assets, privacy and policy boundaries
- [tools/README.md](tools/README.md): Builder status and manifest format
