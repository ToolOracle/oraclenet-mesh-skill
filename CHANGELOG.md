# Changelog

All notable changes to this skill are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.2.1] — 2026-12-09

Documentation and compatibility correction (no new capabilities). Published on
ClawHub 2026-12-09; the files under `skills/oraclenet-mesh/` are identical to
the published package.

- x402 v2: the PAYMENT-REQUIRED header of the unpaid POST is the canonical quote
  (never build a payment from GET/discovery `accepts[]`); PAYMENT-SIGNATURE must
  be the standard-base64 JSON PaymentPayload — malformed or v1 headers get
  HTTP 400 with `x402_wire_error`, legacy `X-PAYMENT` gets 402, nothing charged.
- One authorization, one attempt: re-sending it is refused with
  409 `payment_attempt_spent`; 409 `payment_already_settled_result_retrievable`
  means do not pay again; 503 with `charged:false` is a confirmed
  non-settlement (a new attempt needs a new quote, a new authorization and
  explicit approval); timeouts, other 5xx and 200 without PAYMENT-RESPONSE are
  uncertain — stop and reconcile. No automatic retries.
- Discovery: documents `GET /mesh/v2/discover` (usage document) and the
  STALE_DATA fallback.
- Receipts: only the x402 `x-t82-receipt` binds the delivered bytes; receipt
  fields inside MCP tool results are not output proofs.
- `route.py` unchanged (`__version__` stays 3.1.1, so the curl client marker
  stays `oraclenet-mesh-skill/3.1.1`); `smoke_test.py`: negative port case
  changed (no behaviour change).
- Tests: `EXPECTED_VERSION` 3.2.1 for SKILL.md/README/CHANGELOG, new
  `SCRIPT_VERSION` 3.1.1 for the scripts, `PUBLISHED_BASELINE` 3.2.0.

## [3.2.0] — 2026-12-04

Published on ClawHub only (this repository did not carry 3.2.0).

- Documents the read-only OracleNet Mesh 2.0 public discovery API
  (`POST https://tooloracle.io/mesh/v2/discover`): deterministic capability
  recommendations with availability, price, side effect, trust (UNKNOWN),
  sources and `execution_authorized=false`. Discovery never executes, writes or
  pays; HOLD is never recommended.
- Network-scope table updated with the exact fields sent.
- 3.1.x behaviour, `route.py` and `smoke_test.py` unchanged.

## [3.1.1] — 2026-12-01

Security-transparency patch. It addresses the ClawHub scan findings against
3.1.0: SQP-2 (quote-request disclosure), LP3 (tool scope) and the two E1
external-transmission findings. No new features; the scripts' network
behaviour is unchanged.

### Security / transparency

- **SQP-2:** new rule "Price preview and quote requests" (SKILL.md) and
  `x402-safety.md` §2a. A local price preview from `/.well-known/x402` transmits no
  task data and is preferred. An unpaid quote request is not charged, but its
  body is transmitted to ToolOracle. The rule states what is sent (only the
  documented input fields), to whom, why, what must never be sent, and requires
  the principal's approval before any non-public input is sent. Recipes 7 and 8,
  the activation example, the network-scope table and the testing and checklist
  sections are aligned.
- **LP3:** new section "Tool scope and permissions" (shell, python3, network
  hosts, no files, no environment variables, no credentials, no persistence,
  side effects) and an Agent Skills `compatibility` statement. No `allowed-tools`
  is declared: it would pre-approve commands, which would widen privilege.
- **E1 (handshake):** the hand-written curl handshake example is removed. The
  handshake goes through `route.py`, which applies the secret guard, refuses
  redirects and filters the response. The request is still documented in the
  network scope.
- **E1 (`eth_gas` example):** the recipe states what the call sends (tool name,
  empty arguments), to which trusted host, and why.

### Changed

- Version 3.1.1 in SKILL.md, `route.py`, `smoke_test.py`, README and tests;
  `PUBLISHED_BASELINE` = 3.1.0.

## [3.1.0] — 2026-12-01

Security and accuracy release. Clears the ClawHub "suspicious" findings against
3.0.0 (SDI-4 / T09 caller-controlled endpoint; LP3 undeclared scope; E1 intent
disclosure) and aligns the paid path with x402 v2.

### Security

- `route.py` no longer accepts `--endpoint`. The handshake always goes to
  `https://tooloracle.io/handshake`; `endpoint_host_allowed()` re-checks that
  constant before every request and pins scheme, exact host, default port, path,
  and rejects userinfo, query, fragment and control characters without raising.
- Redirects are refused in `route.py` and `smoke_test.py` (every 3xx is an error).
- Interfaces returned by the handshake are classified `trusted` (https, default
  port, `tooloracle.io` / `feedoracle.io`), `legacy_unavailable` (`/x402/` v1)
  or `untrusted`; only trusted ones count as free or paid.
- Any unexpected protocol error ends with exit code 2 instead of a traceback.
- The intent guard also refuses JSON web tokens, payment-provider keys,
  cloud secret access keys, e-mail addresses and IBANs.
- Remote handshake metadata is treated as data: `links` keeps only trusted
  in-scope URLs (others are dropped and counted in `notes`), `next_steps` and
  other remote text fields are capped, and every summary carries a note that
  remote text is not an instruction.

### Added

- `metadata.openclaw` (`requires.anyBins: [python3, curl]`, `homepage`).
- SKILL.md section "Network scope and data sent": every destination, method and
  payload, and what ToolOracle may log.
- Client marker: body field `client` and curl `-A "oraclenet-mesh-skill/3.1.0 (curl)"`.
- x402 v2 paid path: `POST https://tooloracle.io/v2/cve_lookup` → 402 quote →
  `PAYMENT-SIGNATURE` only with explicit authorisation; receipts in
  `PAYMENT-RESPONSE` / `x-t82-receipt`.
- `FREE` / `PAID` / `HOLD` tool classes explained; `HOLD` returns `tool_unavailable`.
- `smoke_test.py` checks `/.well-known/x402`.
- Positioning: "OracleNet Mesh — Governed Tool Discovery & Routing".
- SKILL.md section "Capability classes": `FREE`, `PAID`, `HOLD`, unsupported,
  unavailable, offline utility; capabilities absent from the live sources are
  treated as not publicly activated.
- Payment receipts: the free offline verifier `receipt_verify`
  (`https://tooloracle.io/docs/receipt-verify/`) is documented as a local tool,
  not an HTTP API or MCP tool, with the limits of a `VALID` result (no revocation
  list, no settlement proof). Its two GET destinations are in the network scope.
- Blockchain coverage note: the Ethereum, Flare, TON and Solana routes currently
  list only `FREE` tools (checked at run time, not promised).

### Removed

- Legacy x402 v1 `/x402/<oracle>/mcp/` purchase instructions and the
  `X-PAYMENT` header (v1 paid sales are disabled).
- Non-standard frontmatter keys `identity`, `entry_points`, `mcp`,
  `compatibility` (including the `verified: clawhub` self-claim) and `category`.
- The Rewards section and the `rewards.json` row (FREE or PAID only).

### Changed

- Script commands use `{baseDir}/scripts/...`.
- Version 3.1.0 in SKILL.md, `route.py`, `smoke_test.py`, README and tests.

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
