## Description: <br>
OracleNet is a live data and capability router for AI agents. An agent describes what it needs in one sentence; OracleNet returns a concrete endpoint for current external data — blockchain state, market and macro figures, research sources, sanctions and risk signals, weather and travel, compliance evidence — together with where that route's price and verification metadata live. The first call is free and requires no account, no API key, and no payment. <br>

This skill is ready for commercial/non-commercial use. <br>

## Publisher: <br>
[tooloracle](https://clawhub.ai/user/tooloracle) <br>

### License/Terms of Use: <br>
MIT-0 for this skill documentation and its bundled scripts. The OracleNet mesh service itself is proprietary and governed by its own terms. <br>

## Use Case: <br>
Developers and agent builders use OracleNet when a task needs data or a capability beyond the model's training cutoff and the right provider is not known in advance: current blockchain, wallet, DEX and DeFi state; market, macro, FX and rate data; web research with citable sources; sanctions and risk signals; weather, flights and travel; job, news and search enrichment; capability discovery for an unfamiliar task; price comparison across routes; and optional regulated-evidence routing. One entry point replaces integrating providers one at a time. <br>

### Deployment Geography for Use: <br>
Global <br>

## Known Risks and Mitigations: <br>
Risk: Agents may send sensitive text to ToolOracle inside the routing intent. <br>
Mitigation: The intent is a routing hint, not a payload. Redact secrets, private keys, access tokens, wallet seeds, regulated personal data and confidential business context before calling. The bundled `route.py` refuses to send an intent that matches common credential patterns. <br>
Risk: Some routed capabilities are metered and require wallet-backed x402 payment. <br>
Mitigation: Free discovery runs first and the free route returns real data. A metered call answers with an HTTP 402 price quote at no cost. Require explicit authorisation and a stated budget before any payment; the bundled scripts contain no code path that sends a payment header. <br>
Risk: An agent may present an unsigned response as verified. <br>
Mitigation: Not every response is signed. The skill defines four distinct verification states and requires local signature checking against the published JWKS before anything is reported as verified. <br>
Risk: Discovery listings on metered routes may advertise tools that are not callable, or omit prices for tools that are. <br>
Mitigation: The skill treats the HTTP 402 challenge as the only authoritative price for a call, and documents the observed failure modes. <br>

## Reference(s): <br>
- [ToolOracle homepage](https://tooloracle.io) <br>
- [OracleNet ClawHub listing](https://clawhub.ai/tooloracle/oraclenet-mesh) <br>
- [Source repository](https://github.com/ToolOracle/oraclenet-mesh-skill) <br>
- [Primary discovery card](https://tooloracle.io/.well-known/agent.json) <br>
- [Live mesh snapshot](https://tooloracle.io/.well-known/agent-pulse) <br>
- [Pricing](https://tooloracle.io/.well-known/pricing.json) <br>
- [Verification policy](https://tooloracle.io/.well-known/verification-policy.json) <br>
