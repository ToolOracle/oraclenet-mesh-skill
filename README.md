# OracleNet Mesh — Governed Tool Discovery & Routing

**Your model has a training cutoff. This skill is a governed route around it.**

Describe what you need in one sentence. OracleNet returns a concrete ToolOracle
endpoint for live external data — blockchain, market and macro, security — and
classifies every tool as `FREE`, `PAID` (x402 v2 over HTTP) or `HOLD`. A tool
that appears in a catalog is not automatically callable; the live class decides.
**Discovery is free: no account, no API key, no payment.**

[![License](https://img.shields.io/badge/License-MIT--0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-3.2.1-green.svg)](CHANGELOG.md)
[![MCP](https://img.shields.io/badge/MCP-2025--03--26-green.svg)](https://modelcontextprotocol.io/)

---

## Install

**From ClawHub** (installs into `skills/oraclenet-mesh`):

```bash
clawhub install oraclenet-mesh
```

**Without ClawHub** — the skill is plain Markdown plus two standard-library
Python scripts, so copying the folder is a complete install:

```bash
src="$(mktemp -d)"
git clone --depth 1 https://github.com/ToolOracle/oraclenet-mesh-skill "$src"
cp -r "$src/skills/oraclenet-mesh" <your-agent-skills-dir>/
rm -rf -- "$src"
```

Any runtime that reads a skill directory of this shape can use it. That is a
file-format statement, not a claim of official integration with any vendor.

## First call — free, 10 seconds

```bash
python3 skills/oraclenet-mesh/scripts/route.py \
  "Check live Ethereum gas and current DeFi yield data"
```

You get back the selected route and which interfaces are safe and free to call
(shortened):

```json
{
  "selected_route": "ETHOracle",
  "confidence": "medium",
  "interfaces": [
    { "protocol": "MCP", "endpoint": "https://tooloracle.io/eth/mcp/", "auth": "none",
      "endpoint_status": "trusted", "free_to_try": true }
  ],
  "payment_required": "false",
  "payment_performed": false
}
```

The handshake can also list legacy x402 v1 interfaces; `route.py` marks them
`legacy_unavailable` (not purchasable) and anything outside `tooloracle.io` /
`feedoracle.io` as `untrusted`.

Then call the free route and get real data — still no key, still no payment:

```bash
curl -sS --proto =https --max-redirs 0 -A "oraclenet-mesh-skill/3.1.1 (curl)" \
  -X POST https://tooloracle.io/eth/mcp/ \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"eth_gas","arguments":{}}}'
```

## Connect over MCP

```json
{
  "mcpServers": {
    "oraclenet": {
      "url": "https://tooloracle.io/quantum/mcp/",
      "transport": "http"
    }
  }
}
```

MCP `2025-03-26`, streamable HTTP. The free tier needs no authentication. Call
`tools/list` to see the current routing tools rather than trusting a number
printed in a README.

## Layout

```
skills/oraclenet-mesh/
├── SKILL.md                      # the skill an agent reads
├── scripts/
│   ├── route.py                  # free handshake only — no payment, no follow-up call
│   └── smoke_test.py             # free surface checks; --offline needs no network
└── references/
    ├── route-recipes.md          # per-domain recipes with payment boundaries
    ├── verification.md           # signatures, JWKS, and the four verification states
    └── x402-safety.md            # the 402 flow, budgets, and what never to do
reports/                          # live baseline and validation evidence
tests/                            # package contract tests
```

## Security model

- **Fixed network scope.** HTTPS to `tooloracle.io` (and `feedoracle.io`
  interfaces) only, default port, no redirects. `route.py` has no endpoint
  option: it always POSTs to `https://tooloracle.io/handshake` and refuses every
  redirect.
- **Free discovery first.** The handshake, the `/.well-known/*` files, and
  `FREE` tools on the `<oracle>/mcp/` routes are free and unauthenticated.
- **No silent payment.** Paid x402 v2 routes (`/v2/...`, listed in
  `/.well-known/x402`) answer an unpaid call with HTTP 402 — a price quote, not
  an error. Neither bundled script has a code path that sends a payment header.
  Payment requires explicit authorisation and a stated budget.
- **Quotes are not charged, but they are not private.** An unpaid quote request
  transmits its body (only the route's documented input) to ToolOracle. Prefer
  the local price preview in `/.well-known/x402`; send non-public input only with
  the principal's approval.
- **Secrets never travel.** The routing intent is a hint, not a payload.
  `route.py` refuses to send an intent matching common credential patterns
  (PEM blocks, token prefixes, 64-hex keys, bearer assignments, seed phrases,
  JSON web tokens, payment-provider keys, cloud secret keys), e-mail addresses
  and IBANs. It is a heuristic and cannot recognise everything.
- **Receipts are checked offline.** Paid `/v2` responses carry an Ed25519
  receipt. The free verifier (`https://tooloracle.io/docs/receipt-verify/`)
  runs locally; it is not an HTTP API or an MCP tool. `VALID` proves the
  signature, not that the key is still trusted or unrevoked.
- **`enforcement_status` wins.** Where a live discovery file says `partial`,
  `planned`, or `may_be_available`, the mechanism is not fully operational —
  and that file outranks any prose in this repository.
- **Verification is explicit.** Not every response is signed. The skill defines
  four distinct states and requires a local JWKS check before anything is called
  verified.
- **No volatile numbers.** Catalog size, tool counts, latency, and per-call
  prices change without a skill release, so this repository names the live file
  that carries the current value instead of copying it.

## Tests

```bash
python3 -m unittest discover -s tests -v      # package contract, offline
python3 skills/oraclenet-mesh/scripts/smoke_test.py --offline
python3 skills/oraclenet-mesh/scripts/smoke_test.py   # free live surfaces
```

The offline suites need no network. The live run performs only free GET requests
and one free handshake; it never pays.

CI runs the offline suites on Python 3.11 and 3.12.

## Versions

| Version | Released | Notes |
|---|---|---|
| **3.2.1** | 2026-12-09 | Documentation and compatibility correction (no new capabilities): x402 v2 PAYMENT-REQUIRED header is the canonical quote; one authorization, one attempt; `GET /mesh/v2/discover` and STALE_DATA fallback documented; `route.py` unchanged |
| 3.2.0 | 2026-12-04 | Documents the read-only OracleNet Mesh 2.0 discovery API (`POST https://tooloracle.io/mesh/v2/discover`); HOLD is never recommended; `route.py` unchanged |
| 3.1.1 | 2026-12-01 | Security-transparency patch: quote-request disclosure (price preview vs quote request), tool-scope section, handshake only through `route.py`; no behaviour change |
| 3.1.0 | 2026-12-01 | Security release: fixed handshake endpoint (no `--endpoint`), no redirects, port/userinfo pinned, interface trust classification, remote-metadata filtering; `metadata.openclaw` and network-scope section; capability classes (FREE / PAID / HOLD); offline receipt verification; x402 v2 paid path; removed legacy v1 and rewards wording |
| 3.0.0 | 2026-07-31 | Repositioned as a live-data router; free-first flow; `route.py` + `smoke_test.py`; verification and x402 safety references; removed unsupported catalog-size, latency, and issuer-state claims |
| 2.1.0 | 2026-05-03 | Cross-platform release (git only, never published to the registry) |
| 2.0.1 | 2026-04-26 | Tag-pointer alignment |
| 2.0.0 | 2026-04-26 | Repositioning: trust-layer → mesh capability router |
| 1.x | 2026-03-02 | Initial OracleNet trust-mesh series |

Full detail in [CHANGELOG.md](CHANGELOG.md).

## What this does not claim

- No partnership or affiliation with OpenClaw, IronClaw, Hermes, NEAR.ai, or any
  other agent platform.
- No regulatory certification, for OracleNet or for anything it returns.
- No guarantee that any given response is signed — most are not.
- No latency guarantee.
- No investment, legal, or compliance advice.

## Links

- **Docs:** [tooloracle.io](https://tooloracle.io)
- **Registry listing:** [clawhub.ai/tooloracle/oraclenet-mesh](https://clawhub.ai/tooloracle/oraclenet-mesh)
- **Free handshake:** `POST https://tooloracle.io/handshake`
- **MCP entry point:** `https://tooloracle.io/quantum/mcp/`
- **Identity:** `did:web:tooloracle.io`
- **Related research (separate, non-commercial, not part of this skill):** [MORPH LIFE](https://github.com/feedoracle/morph-life) — read-only research observatory by FeedOracle Technologies

## License

[MIT-0](LICENSE) for this documentation and its scripts — free to use, modify,
and redistribute, no attribution required. The OracleNet mesh service itself is
proprietary and governed by its own terms.
