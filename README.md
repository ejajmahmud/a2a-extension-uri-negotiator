# A2A Extension URI Negotiator ⚡

<p align="center">
  <img src="assets/architecture.svg" alt="A2A Extension URI Negotiator Architecture" width="100%">
</p>

<p align="center">
  <a href="https://github.com/ejajmahmud/a2a-extension-uri-negotiator/releases"><img src="https://img.shields.io/github/v/release/ejajmahmud/a2a-extension-uri-negotiator?color=blue&label=version" alt="GitHub release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.9+-3776AB.svg?style=flat&logo=python&logoColor=white" alt="Python 3.9+"></a>
  <a href="https://github.com/ejajmahmud/a2a-extension-uri-negotiator/actions"><img src="https://img.shields.io/badge/tests-passing-brightgreen.svg" alt="Tests"></a>
</p>

**A2A Extension URI Negotiator** is a production-ready developer tool and connector: Resolves and validates A2A protocol extension URIs, required capability flags, and version ranges across heterogeneous agent fleets.

---

## 🚀 Problem Statement

Agent2Agent (A2A) AgentCards advertise custom capabilities.extensions URIs with required flags and parameter schemas, causing runtime orchestration failures when clients omit mandatory extensions or send incompatible extension versions.

---

## ⚡ Architecture Flow

```mermaid
flowchart LR
    Card["AgentCard Extensions"] --> Parse["Canonical URI & Version Parser"]
    Client["Client X-A2A-Extensions"] --> Parse
    Parse --> Req{"Required Flag Satisfied?"}
    Req -- "No" --> Fail["Reject: Missing Required"]
    Req -- "Yes" --> Param["Version & Param Validator"]
    Param --> Active["Active Extensions + Fleet Matrix"]
```

---

## 📊 Performance Benchmarks

| Metric | Exact String Header Split | Unchecked Card Merge | A2A Extension URI Negotiator | Improvement |
|---|---|---|---|---|
| Required Extension Gate | 0% enforced | Optional only | 100% strict card gate | **Zero silent contract breaks** |
| Version Segment Parsing | Fails on /v1 vs @1.2 | Ignores versions | Extracts /vN & @semver | **Safe fleet upgrades** |
| Fleet Compatibility | Manual inspection | Pairwise ad-hoc | Full N-agent intersection | **Instant fleet matrix** |

---

## 🛠️ Installation & Quickstart

```bash
pip install a2a_extension_uri_negotiator
```

### Python API

```python
from a2a_extension_uri_negotiator import negotiate_a2a_extensions

agent_card = {
    "name": "TreasuryAgent",
    "capabilities": {
        "extensions": [
            {"uri": "https://a2a-protocol.org/ext/trace/v1.2", "required": True, "params": {"maxDepth": 5}},
            {"uri": "https://a2a-protocol.org/ext/streaming-delta/v1.0", "required": False},
        ]
    },
}
res = negotiate_a2a_extensions(
    agent_card,
    client_extensions=["https://a2a-protocol.org/ext/trace/v1.4"],
)
print(res.compatible, res.active_uris, res.missing_required)
```

### CLI Usage

```bash
a2a-extension-uri-negotiator --help
```

---

## 📄 License

MIT License © 2026 Ejaj Mahmud
