# Changelog

All notable changes to this skill are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.0.0] — 2026-07-31

Major release. The skill was technically accurate but architecture-first: it
explained what OracleNet *is* before a reader learned what it *does for them*.
576 downloads had produced 16 installs. v3 rewrites the package around the first
free call.

### Added

- `scripts/route.py` — sends one free handshake and prints a structured summary
  (selected route, interfaces, whether payment is required). Standard library
  only, `--help` / `--raw` / `--timeout` / `--endpoint`, distinct exit codes for
  success, network error, invalid response, and usage error. It refuses to send
  an intent matching common credential patterns, has no payment code path, and
  makes no automatic follow-up call.
- `scripts/smoke_test.py` — checks the free public surfaces and the handshake,
  with an `--offline` mode that exercises the package contract without network
  access. Performs no payment in any mode.
- `references/route-recipes.md` — recipes for blockchain, market/macro, research,
  sanctions/risk, weather/travel, capability discovery, cheapest-verified-route,
  and free-only operation. Each states its payment boundary and verification
  check, plus a table of recognisable failure modes.
- `references/verification.md` — four explicit verification states, the
  difference between signature, hash, receipt, and provenance envelope, a
  step-by-step local JWKS check, and the documented issuer-state inconsistency.
- `references/x402-safety.md` — the 402 quote flow with a real observed
  challenge, atomic-unit conversion, budget rules, and the no-retry rule for
  ambiguous settlement.
- `tests/` — package contract tests: frontmatter parses, version is consistent
  everywhere, required files exist, forbidden claims are absent, no secrets or
  internal paths, and `route.py` behaves correctly against mocked success,
  timeout, HTTP error, and malformed JSON.
- CI on Python 3.11 and 3.12 with `permissions: contents: read`.
- `reports/V3_BASELINE.md` and `reports/V3_VALIDATION.md` — the read-only
  evidence this release was built on.

### Changed

- **Positioning.** Title is now "Live Data & Capability Router for AI Agents".
  The opening states the user benefit — getting past the training cutoff — before
  any architecture. "Not a tool list, not a single product" is kept as a
  distinction, no longer as the opening pitch.
- **Free-first flow** is now the documented default: understand → free handshake
  → read route → check price and verification → mark paid steps → authorise →
  call → return with provenance and limitations.
- **Result format** is explicitly labelled an internal presentation format, with
  the source named for every field. The handshake returns no price and no
  signature status, so those fields are marked as derived and stay `unknown`
  when not established.
- Tags now lead with `live-data` and `research` alongside the routing and
  verification tags.
- Compatibility metadata separates **verified** paths from **documentary** ones.
  Documentary means the skill is a plain Markdown file plus scripts and can be
  dropped into a runtime that reads that layout — not an official integration.

### Removed

- **"98-oracle catalog".** No live surface reports 98. The discovery card reports
  100 servers with 1096 tools across 7 categories; the live pulse reports 89
  online. The skill now names the live file instead of copying a number that goes
  stale between releases.
- **"~30 ms" routing latency.** The live pulse reports a 45 ms median. The claim
  is removed and not replaced — two observations do not make a latency guarantee.
- **"A dedicated ToolOracle issuer key is planned but not yet deployed."** False
  since 2026-04-28. The dedicated key `tooloracle-issuer-keys-1` is published in
  the JWKS, and the issuer statement signed with it verifies against that key.
- **"Twenty top-level tools"** as a written figure. The count was correct at the
  time of checking, but it is read at runtime via `tools/list` instead.
- **"0.01 USD common baseline"** as a headline price. Pricing is route-dependent
  with per-tool overrides; the 402 challenge is the authoritative price.
- **Welcome-credit promise.** The discovery card mentions one, the live pulse
  reports zero bonus units, and the rewards policy marks it `may_be_available`.
- **Unverified install commands** for runtimes that could not be exercised.
- The compatibility badge asserting a fixed list of compatible platforms.

### Fixed

- Rewards mechanisms are now individually labelled with their live
  `enforcement_status` rather than described as generally working.
- `skill-card.md` is confirmed to be a **generated** registry artifact
  (`clawhub skill verify <slug> --card`), which the publish CLI excludes from
  the upload. It is deliberately not committed here — a hand-written copy would
  be silently dropped at publish and would drift from the real card. The card is
  derived from the skill description, so the v3 rewrite improves it indirectly.
- `repository` metadata points at this repository instead of the organisation.
- The distinction between the MIT-0 skill documentation and the proprietary mesh
  service is stated explicitly.

### Security

- Documented that discovery listings on metered routes are not reliable price
  sources: a tool was observed listed with a `$0.01` annotation while not being
  callable on that route at all, and another was observed with no annotation
  while costing `$0.03`. The 402 challenge is now the single authoritative price.
- Documented that a JSON-RPC `error` member can arrive inside an HTTP 200
  response, so transport status alone is not a success check.
- Added the no-retry rule for ambiguous settlement, to prevent double payment.

## [2.1.0] — 2026-05-03

Cross-platform release. Committed to git but never published to the registry,
which stayed on 2.0.1.

## [2.0.1] — 2026-04-26

Tag-pointer alignment for registry topic tags. No content change vs 2.0.0.

## [2.0.0] — 2026-04-26

Repositioning from trust-layer to mesh capability router. Counts moved to live
discovery files.

## [1.2.0] — 2026-04-06

Privacy, security, and behaviour updates for agents using the mesh.

## [1.1.1] — 2026-04-06

Removed two files that did not belong in the package. No documentation change.

## [1.1.0] — 2026-04-06

Rewrote and streamlined the skill documentation.

## [1.0.0] — 2026-04-06

Initial release — a trust and identity mesh for AI agents.

[3.0.0]: https://github.com/ToolOracle/oraclenet-mesh-skill/releases/tag/v3.0.0
