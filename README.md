# OracleNet — Live Data & Capability Router for AI Agents

**Your model has a training cutoff. This skill is the route around it.**

Describe what you need in one sentence. OracleNet returns a concrete endpoint for
live external data — blockchain, market, research, sanctions, weather, travel,
compliance — plus where to find that route's price and verification status.
**The first call is free: no account, no API key, no payment.**

[![License](https://img.shields.io/badge/License-MIT--0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-3.0.0-green.svg)](CHANGELOG.md)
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
git clone --depth 1 https://github.com/ToolOracle/oraclenet-mesh-skill /tmp/onm
cp -r /tmp/onm/skills/oraclenet-mesh <your-agent-skills-dir>/
rm -rf /tmp/onm
```

Any runtime that reads a skill directory of this shape can use it. That is a
file-format statement, not a claim of official integration with any vendor.

## First call — free, 10 seconds

```bash
python3 skills/oraclenet-mesh/scripts/route.py \
  "Check live Ethereum gas and current DeFi yield data"
```

You get back the selected route, whether it costs anything, and where to look
for price and verification:

```json
{
  "selected_route": "ETHOracle",
  "confidence": "medium",
  "interfaces": [
    { "protocol": "MCP",      "endpoint": "https://tooloracle.io/eth/mcp/",      "auth": "none",          "free_to_try": true  },
    { "protocol": "MCP+x402", "endpoint": "https://tooloracle.io/x402/eth/mcp/", "auth": "x402-payment",  "free_to_try": false }
  ],
  "payment_required": "false",
  "payment_performed": false
}
```

Then call the free route and get real data — still no key, still no payment:

```bash
curl -sS -X POST https://tooloracle.io/eth/mcp/ \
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
├── skill-card.md                 # publisher card for the registry listing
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

- **Free discovery first.** The handshake, the `/.well-known/*` files, and the
  free `<oracle>/mcp/` route are free and unauthenticated. Nothing here needs a
  credential.
- **No silent payment.** Metered routes answer an unpaid call with HTTP 402 — a
  price quote, not an error. Neither bundled script has a code path that sends a
  payment header. Payment requires explicit authorisation and a stated budget.
- **Secrets never travel.** The routing intent is a hint, not a payload.
  `route.py` refuses to send an intent matching common credential patterns
  (PEM blocks, token prefixes, 64-hex keys, bearer assignments, seed phrases).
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
| **3.0.0** | 2026-07-31 | Repositioned as a live-data router; free-first flow; `route.py` + `smoke_test.py`; verification and x402 safety references; removed unsupported catalog-size, latency, and issuer-state claims |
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

## License

[MIT-0](LICENSE) for this documentation and its scripts — free to use, modify,
and redistribute, no attribution required. The OracleNet mesh service itself is
proprietary and governed by its own terms.
