# OracleNet Mesh v3 — Validation

**Date:** 2026-07-31 (checks run 09:10–09:20 UTC)
**Branch:** `release/oraclenet-mesh-v3`
**Target version:** 3.0.0 (registry baseline 2.0.1, git baseline 2.1.0)

**No payment was executed. No write operation was performed against any external
service. No message was posted to the inbox, no deal was opened, no reward was
claimed, and no contact was initiated.**

---

## 1. Local tests

`python3 -m unittest discover -s tests` — **71 tests, 71 passed, 0 failed.**

| Suite | Covers |
|---|---|
| `test_package_contract.py` | required files, frontmatter parses as YAML, name matches slug, version is 3.0.0 everywhere, tags well-formed and ≤ 10, scripts import stdlib only, no stray executables, install commands consistent, relative Markdown links resolve, fenced JSON blocks parse, package contents exactly as declared |
| `test_claims.py` | removed claims absent, forbidden claims absent, no secrets, no internal paths, no payment path in scripts, positive controls for every rule |
| `test_route_script.py` | `--help`, `--version`, mocked success, `--raw`, timeout, URL error, HTTP error, non-JSON, JSON array, non-200 status, four usage errors, secret guard (6 credential intents blocked, 8 ordinary intents pass), summarize edge cases, smoke test offline mode |

### Guard design

The claim guard scans **only the shipped payload** — `SKILL.md`,
`references/*.md`, `scripts/*.py`. `CHANGELOG.md` and `reports/` quote the
removed claims in order to document their removal; scanning them would make the
correction trip its own guard.

It is also negation-aware, because `SKILL.md` has to be able to say *"never
claim every response is signed"* without that sentence registering as the claim
it prohibits.

Every rule reports its hit count, and every rule carries a **positive control**
asserting it still matches a synthetic sample. A rule that silently stops
matching therefore fails loudly instead of passing empty. One such control
caught a real defect during development: an early key-material rule was a plain
substring check and flagged `route.py`'s own credential-detection pattern —
the guard reporting the guard. It was replaced with a rule that matches the act
of *loading* a secret (`getenv`, `environ`, assignment) plus a check that the
scripts perform no file or process I/O at all.

## 2. CI

`.github/workflows/ci.yml`

- Python **3.11** and **3.12**, `fail-fast: false`
- `permissions: contents: read`
- Actions pinned to commit SHAs (`actions/checkout` v4 `11d5960a…`,
  `actions/setup-python` v5 `a26af69b…`)
- Steps: compileall → unittest → offline smoke test → `route.py --help` →
  assert exit 64 for a credential-bearing intent → assert exit 64 for a missing
  intent
- Only test-time dependency: `PyYAML==6.0.2`, used by the test suite to parse
  frontmatter. The shipped scripts are standard library only, which
  `test_package_contract.py` enforces.
- No secret is referenced by the workflow. It cannot publish and cannot pay.

## 3. Live surfaces

`smoke_test.py` (live mode) — **16 checks, 16 passed, 0 failed,
`payment_performed: false`.**

| Check | Result |
|---|---|
| `/.well-known/agent.json` | HTTP 200, 40 top-level keys |
| `/.well-known/agent-pulse` | HTTP 200, 18 top-level keys |
| `/.well-known/deal-capabilities.json` | HTTP 200, 10 top-level keys |
| `/.well-known/pricing.json` | HTTP 200, 11 top-level keys |
| `/.well-known/rewards.json` | HTTP 200, 15 top-level keys |
| `/.well-known/verification-policy.json` | HTTP 200, 15 top-level keys |
| `/.well-known/jwks.json` | HTTP 200 |
| `/.well-known/do-not-contact.json` | HTTP 200, 11 top-level keys |
| `POST /handshake` | HTTP 200, 1 interface, 1 free |
| `GET /quantum/mcp/` | HTTP 200, `protocol: "MCP"` |

Additional free checks performed during the build:

| Check | Result |
|---|---|
| MCP `initialize` | HTTP 200, `protocolVersion: 2025-03-26` |
| MCP `initialize` with a deliberately different requested version | still returned `2025-03-26` — **server-pinned, not echoed** |
| MCP `tools/list` on `/quantum/mcp/` | 20 tools |
| `tools/list` on free routes `/eth/`, `/macro/`, `/research/` | HTTP 200 with 10 / 33 / 11 tools, no auth |
| `tools/call eth_gas` on the **free** route | HTTP 200 with live data, no credential, no payment |
| `tools/call` on a metered route without payment | **HTTP 402** with a well-formed `accepts[]` quote |
| Issuer statement JWS verified against the published JWKS | **VALID** (`kid: tooloracle-issuer-keys-1`, ES256K) |
| Handshake routing across 6 intent families | ETHOracle, MacroOracle, ResearchOracle, AMLOracle, FlightOracle, InvoiceOracle — each with one free and one metered interface |

**The activation claim is proven end to end:** install → free handshake → free
route → real live data, with no account, no key, and no payment at any step.

## 4. Skill structure

```
skills/oraclenet-mesh/
├── SKILL.md
├── scripts/route.py
├── scripts/smoke_test.py
├── references/route-recipes.md
├── references/verification.md
└── references/x402-safety.md
```

Verified by test, not by inspection: the package directory contains exactly
these entries, every file named in SKILL.md's bundled-files table exists, and no
executable code sits outside `scripts/`.

A `clawhub skill publish --dry-run` reported `fileCount: 6` against 7 files on
disk. Chasing that one-file gap found the cause: **`skill-card.md` is a
generated registry artifact** (`clawhub skill verify <slug> --card`), and the
publish CLI excludes that filename from the upload. A hand-written copy had been
added on the assumption that its absence from git was drift; it was removed, and
a test now asserts it stays absent. Had the count not been checked against disk,
the repository would have carried a hand-edited generated file that silently
never reached the registry.

## 5. Claim check

| Claim in 2.x | Live finding | v3 |
|---|---|---|
| "98-oracle catalog" | no surface reports 98 (100 total / 89 online / 1096 tools) | removed, points at live discovery |
| "~30 ms" routing | live median 45 ms; measured 44 ms and 23 ms | removed, not replaced |
| "dedicated issuer key planned, not deployed" | key published, activation JWS verifies | corrected; drift documented |
| "Twenty top-level tools" | correct today, but volatile | read at runtime via `tools/list` |
| "0.01 USD common baseline" | range 0.005–0.15, per-tool overrides | removed; 402 is authoritative |
| welcome credit | pulse reports 0 bonus units; policy says `may_be_available` | not claimed |
| rewards generally working | `partial` / `planned` / `may_be_available` | each labelled with its status |
| compatibility badge | not exercisable | verified vs documentary split |
| MIT-0 | service card says `Proprietary` | skill is MIT-0, service is not — stated |

**New findings that shaped the safety guidance** (all observed live, no payment):

1. On one metered product route, `tools/list` advertised **31 tools while only
   2 were registered**. A tool listed **with** `x402_price_usd: "$0.01"` returned
   HTTP 400 `X402_UNKNOWN_TOOL`; a tool listed **without** a price cost **$0.03**
   when called. The error's own suggested free alternative did not exist either.
   → the 402 challenge is documented as the only authoritative price.
2. A tool-level failure arrived as a JSON-RPC `error` member inside an
   **HTTP 200** response. → the skill tells agents to check `error` even on 200.
3. The gateway rejected the unknown tool **before** any charge, which is the
   correct fail-closed behaviour and is noted as such.

## 6. Payment safety

- No payment executed, in any phase.
- Neither shipped script contains an `X-PAYMENT` code path — asserted by test.
- Scripts perform no file I/O, no process spawning, and read no environment
  variables — asserted by test, so they cannot pick up a wallet credential.
- The 402 flow was exercised **as a quote only**: a metered tool was called
  without a payment header, the 402 challenge was read, and nothing further was
  sent.
- CI holds no secret and has no publish or payment step.

## 7. Publishing readiness

| Gate | Status |
|---|---|
| Local tests green | ✅ 71/71 |
| CI configured for 3.11 + 3.12, least privilege | ✅ |
| Live smoke green | ✅ 16/16 |
| No security finding open | ✅ |
| No unsupported claim remaining in shipped files | ✅ enforced by test |
| Version higher than published | ✅ 3.0.0 > 2.0.1 |
| Authenticated identity owns the skill | ✅ `ToolOracle` = owner `tooloracle` |
| Update path, not duplicate | ✅ existing slug `oraclenet-mesh` |
| No payment executed | ✅ |
| No other repository touched | ✅ |

## 8. Remaining limitations

1. **`verification-policy.json` v1.0.0 is stale** — it still declares the issuer
   as non-dedicated and the migration as `planned`, three months after the
   dedicated key was activated and while the JWKS publishes that key. This is an
   operator-side fix on tooloracle.io, outside this repository. v3 documents the
   disagreement and tells agents to verify by `kid` against the JWKS.
2. **The metered `xrpl` route's discovery listing is inconsistent** with what is
   actually callable (finding 5.1). Operator-side; v3 documents the failure mode
   so agents survive it.
3. **`agent.json` free-tier text promises a welcome credit** that `agent-pulse`
   reports as zero. Operator-side; v3 does not repeat the promise.
4. **Runtime compatibility beyond ClawHub and a plain skill directory is
   documentary.** Hermes, Codex, Cursor and OpenCode could not be exercised
   here. They are listed as documentary, not as integrations.
5. **Live numbers are deliberately absent from the skill.** Anyone wanting a
   current catalog size must read `agent-pulse`. This is intentional and is why
   the figures in this report carry a timestamp.
6. **Signature coverage per route is not enumerated.** Which tools sign is
   declared per tool card; the skill teaches the check rather than shipping a
   list that would go stale.
