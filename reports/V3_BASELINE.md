# OracleNet Mesh v3 — Live Baseline & Truth Check

**Date:** 2026-07-31
**Method:** read-only. Free GET requests, one free `POST /handshake`, free MCP
`initialize` + `tools/list`. No payment, no settlement, no write operation, no
inbox message, no outreach.
**Purpose:** establish what is actually true on the live surfaces before any
file in this repository is changed.

---

## 1. Version baseline

| Where | Version | Notes |
|---|---|---|
| GitHub `skills/oraclenet-mesh/SKILL.md` frontmatter | **2.1.0** | never published to ClawHub |
| GitHub repo state | 1 commit (`143f87d`), no tags, no releases, no CI | |
| ClawHub `oraclenet-mesh` latest | **2.0.1** | published 2026-04-25, entry updated 2026-05-11 |

**GitHub is one minor version ahead of ClawHub.** The `2.1.0` cross-platform
release exists only in git; the registry never received it. v3.0.0 supersedes
both.

### ClawHub entry (baseline)

- **Slug:** `oraclenet-mesh` (owner handle `tooloracle`)
- **Downloads:** **576**
- **Installs:** **16**
- **Stars:** 0 · **Comments:** 0 · **Versions:** 6
- **Version history:** 1.0.0, 1.1.0, 1.1.1, 1.2.0, 2.0.0, 2.0.1
- **Files in 2.0.1:** `SKILL.md` (7.2 KB), `skill-card.md` (2.5 KB)
- **Moderation:** CLEAN (`scanner.vt.clean`, engine v2.4.24)
- **License:** MIT-0

**Activation gap: 576 downloads → 16 installs (~2.8 %).** This is the number v3
targets. The problem to solve is not reach, it is that a downloading agent does
not reliably reach a first successful free call.

### GitHub ↔ ClawHub drift

- `skill-card.md` is published on ClawHub but does **not** exist in this
  repository. **This is correct, not drift** — see the correction below.
- Published `2.0.1` frontmatter sets `repository: https://github.com/ToolOracle`
  (the organisation, not the repository).
- Published `2.0.1` frontmatter has no `version:` key; the git `2.1.0` frontmatter does.
- Tag pointers `agents`, `identity`, `network`, `reputation`, `security`, `trust`
  are still bound to 1.x versions and will stay there — dropping a tag does not
  create a duplicate skill.

---

## 2. Live surfaces verified

All twelve requested surfaces were reachable.

| Surface | HTTP | Observation |
|---|---|---|
| `POST /handshake` | **200** | JSON-LD (ANP `HandshakeResponse`), 44 ms, 1 285 B |
| `GET /handshake` | 405 | method not allowed — POST is required |
| `/.well-known/agent.json` | 200 | A2A card, `protocolVersion` `0.3.0`, `version` `5.2.0` |
| `/.well-known/agent-pulse` | 200 | live snapshot, `ttl_seconds` 300 |
| `/.well-known/deal-capabilities.json` | 200 | per-interaction `enforcement_status` |
| `/.well-known/pricing.json` | 200 | free tiers explicit |
| `/.well-known/rewards.json` | 200 | per-mechanism `enforcement_status` |
| `/.well-known/verification-policy.json` | 200 | **stale — see §4.3** |
| `/.well-known/jwks.json` | 200 | 4 keys |
| `/.well-known/do-not-contact.json` | 200 | `checked_before_send: true` |
| `/skill.md` | 200 | generic agent skill, text/markdown |
| `/quantum/mcp/` | 200 | GET returns hint; POST JSON-RPC works |
| `/a2a/inbox` | 200 | GET returns inbox metadata only |

---

## 3. Claims that are live-backed (keep)

### 3.1 MCP protocol version `2025-03-26` — **confirmed, pinned**

`initialize` returns `2025-03-26`. Re-tested with a deliberately different
requested version (`2024-11-05`); the server still returned `2025-03-26`, so
this is a server-pinned value and not an echo of the client's request.

### 3.2 Twenty MCP tools — **confirmed independently**

`tools/list` returns exactly 20 tools. The names match the `GET /quantum/mcp/`
hint: `quantum_join`, `quantum_trust_passport`, `quantum_rate`,
`quantum_reputation`, `quantum_refer`, `quantum_history`, `quantum_offer`,
`quantum_deal`, `quantum_intent`, `quantum_route`, `quantum_preflight`,
`quantum_settle`, `quantum_status`, `quantum_nodes`, `neural_status`,
`quantum_scan`, `quantum_subscribe`, `quantum_feed`, `quantum_ask`,
`quantum_execute`.

Still treated as volatile: the skill points at `tools/list`, it does not
hardcode the number.

### 3.3 Free, unauthenticated discovery path — **confirmed**

`pricing.json → tiers.discovery` and `deal-capabilities.json → discovery` both
declare `cost: free`, `auth: none`, `enforcement_status: implemented`.
`soft_handshake` and `capability_query` are likewise free / `auth: none`.
No credential was sent in any request in this baseline; every call succeeded.

### 3.4 x402 / USDC / Base — **confirmed live**

- `agent.json → payment`: protocol `x402`, network `base`, `chain_id` 8453,
  currency USDC, asset `0x8335…2913`.
- `agent.json → securitySchemes.x402Pay`: `"LIVE — inbound payment verified
  before delivery; settled on Base mainnet (eip155:8453)"`,
  `x-nomos-settlement_enabled: true`.
- `agent-pulse → cost_model` and `pricing.json → tiers.paid_call` agree.

USDC-on-Base may therefore be stated. **No payment was executed in this baseline.**

### 3.5 Signing and local verification — **confirmed cryptographically**

- `jwks.json` contains `tooloracle-issuer-keys-1` (EC / secp256k1 / ES256K),
  plus legacy `fo-ecdsa-v1`, `feedoracle-mcp-es256k-1`, and a post-quantum
  `feedoracle-mldsa65-1` (ML-DSA-65).
- `/.well-known/issuer-statement.json` carries a JWS with header
  `{alg: ES256K, kid: tooloracle-issuer-keys-1}`.
- **The JWS signature was verified locally against the published JWKS key: VALID.**
  Payload: `iss https://tooloracle.io`, `sub did:web:tooloracle.io`,
  `iat 2026-04-28T15:16:27+00:00`, purpose "Dedicated ToolOracle issuer key activation".

So `verification.local_verification: supported` is not merely declared — it was
exercised. What is **not** provable is that any given tool response is signed;
that remains per-route.

### 3.6 Identity and rules of engagement — confirmed

`did:web:tooloracle.io`; `do-not-contact.json` declares
`enforcement.checked_before_send: true` with a defined scope; `/a2a/inbox`
declares `machine_readable_only: true` and supports `opt_out`.

---

## 4. Drift, contradictions, and claims that must be removed or weakened

### 4.1 "98-oracle catalog" — **false, remove**

Present in both README.md and SKILL.md. No live surface reports 98.

- `agent.json → catalog_summary`: **100** servers, **1096** tools, **7** categories
- `agent-pulse → mesh_state`: **89** `servers_online`, **1096** `tools_available`, **8** `mesh_nodes`

Total-vs-online are two different denominators and not in themselves a
contradiction, but neither equals 98. **Resolution:** state no catalog size at
all; point at `agent-pulse`, whose own `numbers_policy` says the integers are
live and refreshed roughly every 5 minutes.

### 4.2 "~30 ms" routing latency — **not supported, remove**

README and SKILL.md both promise a route "in ~30 ms".
`agent-pulse → performance.median_latency_ms` is **45** (sample size 3 802,
error rate 0.37 %). The single handshake measured here took **44 ms**.

Two observations do not establish a latency guarantee in any case. **Resolution:**
drop the latency claim entirely; do not replace it with 45 ms.

### 4.3 Issuer key state — **stale in the doc the skill calls authoritative**

Four surfaces, three agree and one disagrees:

| Source | Says |
|---|---|
| `jwks.json` | `tooloracle-issuer-keys-1` **is published** |
| `issuer-statement.json` | dedicated key **activated 2026-04-28**, JWS **verifies** |
| `agent.json → verification` | `issuer_key_state: "dedicated_active"` |
| `verification-policy.json` v1.0.0 | `is_dedicated_to_tooloracle: false`, `migration_status: "planned"`, "not yet deployed" |

The current SKILL.md v2.1.0 repeats the last one: *"a dedicated ToolOracle issuer
key is planned but not yet deployed"*. That statement is **false as of
2026-04-28** and has been for three months.

**Resolution in this repository:** v3 states that the dedicated issuer key is
published in JWKS and evidenced by a verifiable issuer statement, that legacy
FeedOracle keys remain in JWKS for historical verification, and that
`verification-policy.json` v1.0.0 has not yet been regenerated and still
describes the pre-migration state. Agents are told to verify by `kid` against
JWKS rather than trusting either prose.

**Server-side follow-up (outside this repository, not a blocker for v3):**
`verification-policy.json` should be regenerated. Until then two live surfaces
contradict each other.

### 4.4 Per-call price "0.01 USD" — weaken

`pricing.json` states `common_baseline_usd: 0.01` but immediately qualifies it:
*"not a contractual guarantee and per-tool overrides apply"*.
`agent.json → pricing_range_usd` is min 0.005 / median 0.02 / max 0.15.

**Resolution:** no headline price. Route-dependent; read the per-tool card and
the 402 challenge.

### 4.5 Welcome credit — **do not claim**

`agent.json → payment.free_tier` says `kya_register` "grants a one-time welcome
credit". `agent-pulse → cost_model.welcome_bonus_units_new_wallets` is **0**.
`rewards.json → welcome_bonus.enforcement_status` is **`may_be_available`**.

**Resolution:** the skill does not promise a welcome bonus.

### 4.6 Rewards — state enforcement explicitly

`rewards.json → implementation_status: "policy_declared_partial_enforcement"`.
Per mechanism: `originator_reward` **partial**, `referrer_reward` **partial**,
`referred_agent_discount` **planned**, `welcome_bonus` **may_be_available**.
Units are not cash (`cash_payout: false`).

**Resolution:** keep the section, label every mechanism with its live status,
and never present rewards as an earned entitlement.

### 4.7 Platform compatibility — separate documentary from official

README carries a badge "Compatible — Hermes | OpenClaw | Claude Code | Codex |
Cursor" and gives commands such as `hermes skills tap …` and
`ironclaw mcp add …`. None of these runtimes could be exercised here, so the
commands are unverified.

Additionally, `do-not-contact.json` lists the domain **`openclaw.com`** with the
reason that it is a parked page used for out-of-protocol outreach. Whether or
not that domain is the same project as the `openclaw` GitHub organisation behind
ClawHub, advertising "OpenClaw compatibility" while the operator's own
do-not-contact list blocks that domain is inconsistent.

**Resolution:** v3 verifies and keeps only what can be checked — the ClawHub
install path and the plain-file install path. Everything else is listed as
"documentary: the skill is a plain Markdown file plus scripts and can be dropped
into any runtime that reads that format", explicitly not as an official
integration or partnership.

### 4.8 Service licence vs. skill licence

`agent.json → license` is **"Proprietary"**; this repository is **MIT-0**.
Not a contradiction — the skill documentation is MIT-0, the mesh service behind
it is not — but v3 says so explicitly so no reader infers the service is MIT-0.

### 4.9 Handshake does not return price or verification metadata

The live handshake response contains `classification` (oracle, confidence,
reasoning, source), `classifier_status`, `routing.interfaces[]`
(`protocol`, `endpoint`, `auth`), `links`, and `next_steps`.

It does **not** contain a price, a cost estimate, or a signature status.
`routing.interfaces[].auth` is the only payment-adjacent signal
(`none` vs `x402-payment`).

**Resolution:** the recommended agent result format is labelled an **internal
presentation format**. Fields such as `price_status`, `estimated_cost` and
`verification_status` are derived from `pricing.json`, the per-tool MCP card and
the 402 challenge — the skill states for each field where the value comes from,
and that unknown values stay `unknown` rather than being invented.

### 4.10 Minor: discovery-card inconsistency

`agent.json → mcpServers` lists only "AgentGuard MCP"
(`https://tooloracle.io/guard/mcp/`); the working `/quantum/mcp/` entry point is
advertised via `agent-pulse → connect` instead. Not a skill claim — noted for
the operator.

---

## 5. Publishing blockers

**None that block building and publishing v3.0.0.**

Conditions checked:

| Condition | Status |
|---|---|
| Target version higher than published | 3.0.0 > 2.0.1 ✅ |
| Authenticated identity owns the skill | token identity `ToolOracle` = owner handle `tooloracle` ✅ |
| Update path, not duplicate | existing slug `oraclenet-mesh` will be reused ✅ |
| Moderation state clean | CLEAN ✅ |
| Live surfaces reachable | 12/12 ✅ |
| Payment required to validate | no — free discovery is sufficient ✅ |

Open items that do **not** block this release:

1. `verification-policy.json` v1.0.0 is stale (§4.3) — operator-side fix.
2. `agent.json` free-tier welcome-credit text conflicts with `agent-pulse` (§4.5) — operator-side.
3. ~~`skill-card.md` exists on ClawHub but not in git — v3 should republish it
   from this repository.~~ **Corrected during the build.** `skill-card.md` is a
   **generated** registry artifact, emitted by
   `clawhub skill verify <slug> --card`, and the publish CLI excludes that exact
   filename from the upload. A hand-written copy was briefly added and then
   removed: it would have been silently dropped at publish and would have
   drifted from the real card. Its absence from git was correct all along.
   The generated card is derived from the skill description, so rewriting
   `SKILL.md` is what actually improves it.

---

## 6. Rule applied throughout v3

No volatile integer is written into the skill. Catalog size, tool count,
latency, per-call price and reward amounts all change without a skill release,
so the skill names the discovery file that carries the current value instead of
copying the value. `enforcement_status` in the live files is authoritative over
any prose in this repository.
