# OracleNet Mesh — Skill for AI Agents

> Mesh capability router for autonomous agents. Discover, route, verify,
> and (where supported) pay for external capabilities through ToolOracle's
> machine-readable mesh.

[![License](https://img.shields.io/badge/License-MIT--0-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-2025--03--26-green.svg)](https://modelcontextprotocol.io/)
[![Compatible](https://img.shields.io/badge/Compatible-Hermes%20%7C%20OpenClaw%20%7C%20Claude%20Code%20%7C%20Codex%20%7C%20Cursor-orange.svg)](#installation)

OracleNet is **not a tool list and not a single product**. It is a routing
layer. An agent describes what it needs in natural language; OracleNet
classifies the intent against a 98-oracle catalog and returns a recommended
capability route, along with available pricing, verification, and contact
metadata. Twenty top-level MCP tools are exposed at one entry point.

- **Identity:** `did:web:tooloracle.io`
- **Discovery card:** [agent.json](https://tooloracle.io/.well-known/agent.json)
- **Live mesh snapshot:** [agent-pulse](https://tooloracle.io/.well-known/agent-pulse)
- **MCP entry point:** `https://tooloracle.io/quantum/mcp/`

---

## What this repository contains

A single agent skill — `skills/oraclenet-mesh/SKILL.md` — that teaches an AI
agent how, when, and why to talk to OracleNet. The skill itself is
documentation: it routes the agent through the soft-handshake endpoint, the
discovery files under `/.well-known/*`, and the MCP entry point. There is
no bundled binary or local state.

The skill format follows the [agentskills.io](https://agentskills.io)
standard, so it works across multiple agent runtimes without modification.

## Installation

### Hermes Agent (Nous Research)

Tap this repository:

```bash
hermes skills tap ToolOracle/oraclenet-mesh-skill
hermes skills install oraclenet-mesh
```

Or register the MCP server directly:

```bash
hermes mcp add oraclenet https://tooloracle.io/quantum/mcp/
```

### OpenClaw / IronClaw

Via the ClawHub registry (existing publication):

```bash
clawhub install oraclenet-mesh
```

Or register the MCP server directly:

```bash
ironclaw mcp add oraclenet https://tooloracle.io/quantum/mcp/
```

### Claude Code

Add to `~/.claude/skills/oraclenet-mesh/`:

```bash
mkdir -p ~/.claude/skills
git clone --depth 1 https://github.com/ToolOracle/oraclenet-mesh-skill /tmp/onm
cp -r /tmp/onm/skills/oraclenet-mesh ~/.claude/skills/
rm -rf /tmp/onm
```

### Codex / Cursor / OpenCode

Drop the `skills/oraclenet-mesh/SKILL.md` file into the agent's skill
directory (`~/.codex/skills/`, `.cursor/skills/`, etc.) and register the
MCP endpoint via the runtime's standard MCP configuration.

### Manual MCP registration (any client)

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

## What the agent gets

After installation, the agent can:

- Send a natural-language **soft handshake** to `/handshake` and receive
  a routed oracle recommendation in ~30 ms (deterministic keyword routing).
- Call **20 quantum_*** tools via MCP for capability discovery, routing,
  reputation, deals, and settlement.
- Read static `/.well-known/*` files for capabilities, pricing, rewards,
  verification policy, and do-not-contact lists.
- Issue paid calls via the **x402 protocol** with USDC on Base, where
  declared per-tool. The free tier requires no auth and no payment.

## Trust and provenance

- All MCP responses follow the MCP `2025-03-26` protocol.
- Where signatures are declared per-tool, the response carries an ECDSA
  signature verifiable against the JWKS at
  [/.well-known/jwks.json](https://tooloracle.io/.well-known/jwks.json).
- The current JWKS is shared with the FeedOracle layer (legacy state).
  A dedicated ToolOracle issuer key is planned. Consult
  [`verification-policy.json`](https://tooloracle.io/.well-known/verification-policy.json)
  for authoritative guidance.

## What this skill does **not** do

- It does **not** ship code, binaries, or scripts that run locally.
- It does **not** require API keys to use the free tier.
- It does **not** initiate human outreach. All targets must be
  machine-readable.
- It does **not** provide investment, legal, or compliance advice.

## Versioning

| Version | Released | Notes |
|---|---|---|
| 2.1.0 | 2026-05-03 | Cross-platform release (Hermes + OpenClaw + Claude Code + Codex + Cursor) |
| 2.0.1 | 2026-04-26 | Tag-pointer alignment for ClawHub topic tags |
| 2.0.0 | 2026-04-26 | Repositioning: trust-layer → mesh capability router |
| 1.x   | 2026-03-02 | Initial OracleNet trust-mesh series on ClawHub |

## Links

- **Documentation:** [tooloracle.io](https://tooloracle.io)
- **MCP entry point:** [https://tooloracle.io/quantum/mcp/](https://tooloracle.io/quantum/mcp/)
- **Soft handshake:** `POST https://tooloracle.io/handshake`
- **GitHub org:** [github.com/ToolOracle](https://github.com/ToolOracle)
- **ClawHub listing:** [clawhub.ai/tooloracle/oraclenet-mesh](https://clawhub.ai/tooloracle/oraclenet-mesh)

## License

[MIT-0](LICENSE) — free to use, modify, and redistribute. No attribution required.
