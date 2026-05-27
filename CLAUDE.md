# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A thin downstream Docker image that layers a single source patch onto the official Home Assistant container. The patch applies [pyatv PR #2847](https://github.com/postlund/pyatv/pull/2847) (Apple TV Companion fix for tvOS 26.5) to whatever `pyatv` ships inside HA. This repo exists only until that PR lands in a `pyatv` release that HA bundles — then delete it.

## Build / run

Local build (pin to a real HA tag, not `stable`, so the patch's version check is meaningful):

```
docker build --build-arg HA_VERSION=2026.5.1 -t ha-custom .
```

CI build via GitHub Actions: trigger `.github/workflows/build-image.yml` (`workflow_dispatch` with `ha_version` input, or push to `main` which uses `stable`). Pushes multi-arch images to `ghcr.io/<owner>/<repo>:<ha_version>` and `:latest`.

There is no test suite. "Tests" = the build succeeds (the patch script `sys.exit`s on any drift, failing the docker layer).

## Architecture

Three files do the whole job:

- `Dockerfile` — `FROM ghcr.io/home-assistant/home-assistant:${HA_VERSION}`, copies in the patch script, runs it, deletes it. No other layers.
- `patch_pyatv.py` — runs inside the build. Asserts `pyatv == 0.17.0`, locates `pyatv/protocols/companion/api.py`, inserts a `_tv_rc_session_start` method and a call to it in `connect()`. Idempotent: bails early if the marker `_tv_rc_session_start` is already present.
- `.github/workflows/build-image.yml` — QEMU + Buildx, builds `linux/amd64,linux/arm64`, pushes to GHCR. The `outputs:` line forces **gzip compression and Docker (v2) media types** (not zstd / OCI) so the image is pullable by older Docker daemons (e.g. 20.10.x on Jetson hosts) that can't decompress zstd or parse OCI manifests. Do not "simplify" this back to `push: true` — that reintroduces the default zstd/OCI output and breaks those hosts.

`docker-compose.yml` is a reference stack for end users (Portainer-style); it isn't used by the build.

## The patch is intentionally brittle

`patch_pyatv.py` fails hard on three conditions, in this order:

1. `pyatv` version is not exactly `0.17.0` → bump `EXPECTED_VERSION` only after re-verifying PR #2847 still applies cleanly to the new pyatv source.
2. The `connect()` call site (`await self._session_start()\n        await self._text_input_start()`) is not found verbatim → upstream refactored; re-derive the patch from the current PR diff.
3. The `_session_stop` anchor is not found → same as above.

When bumping `HA_VERSION` and the build fails on (1), do not blindly raise the expected version. Open the bundled `pyatv` source, confirm the PR #2847 changes are not already present, then update both `EXPECTED_VERSION` and (if needed) the `call_old` / `anchor` strings together.

When PR #2847 ships in an HA-bundled pyatv release, retire this repo rather than maintaining the patch.
