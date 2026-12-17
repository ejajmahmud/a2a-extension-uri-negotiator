"""Core A2A extension URI parser, required-flag negotiator, and fleet matrix builder."""
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple
from urllib.parse import urlparse


VERSION_SUFFIX_RE = re.compile(r"(?:/v|@)(\d+)(?:\.(\d+))?(?:\.(\d+))?$")
URN_RE = re.compile(r"^urn:[a-z0-9][a-z0-9-]{0,31}:[a-z0-9()+,\-.:=@;$_!*'%/?#]+$", re.I)


class A2AExtensionError(ValueError):
    """Raised when an A2A extension URI or AgentCard capabilities structure is invalid."""


@dataclass(frozen=True)
class ParsedExtensionUri:
    """Normalized extension URI separated into family base and semantic version tuple."""

    raw_uri: str
    family_uri: str
    version: Optional[Tuple[int, int, int]]


@dataclass(frozen=True)
class A2AExtensionSpec:
    """Parsed extension declaration from an A2A AgentCard."""

    uri: str
    family_uri: str
    version: Optional[Tuple[int, int, int]]
    required: bool
    params: Dict[str, Any]
    description: str = ""


@dataclass(frozen=True)
class A2AExtensionNegotiationResult:
    """Negotiation result between a client extension list and an AgentCard."""

    compatible: bool
    agent_name: str
    active_uris: Tuple[str, ...]
    missing_required: Tuple[str, ...]
    version_mismatches: Tuple[str, ...]
    unsupported_client_uris: Tuple[str, ...]
    resolved_params: Dict[str, Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "compatible": self.compatible,
            "agent_name": self.agent_name,
            "active_uris": list(self.active_uris),
            "missing_required": list(self.missing_required),
            "version_mismatches": list(self.version_mismatches),
            "unsupported_client_uris": list(self.unsupported_client_uris),
            "resolved_params": self.resolved_params,
        }


@dataclass(frozen=True)
class FleetCompatibilityReport:
    """Cross-fleet intersection of A2A extensions across multiple AgentCards."""

    agent_count: int
    common_families: Tuple[str, ...]
    all_required_families: Tuple[str, ...]
    incompatible_agents: Dict[str, Tuple[str, ...]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_count": self.agent_count,
            "common_families": list(self.common_families),
            "all_required_families": list(self.all_required_families),
            "incompatible_agents": {k: list(v) for k, v in self.incompatible_agents.items()},
        }


def parse_extension_uri(uri: str) -> ParsedExtensionUri:
    """Validate an A2A extension URI (https:// or urn:) and extract version suffix."""
    if not isinstance(uri, str) or not uri.strip():
        raise A2AExtensionError("Extension URI must be a non-empty string")

    cleaned = uri.strip()
    if "#" in cleaned or ".." in cleaned or any(ch.isspace() for ch in cleaned):
        raise A2AExtensionError(f"Illegal fragment, traversal, or whitespace in extension URI '{cleaned}'")

    if cleaned.lower().startswith("urn:"):
        if not URN_RE.match(cleaned):
            raise A2AExtensionError(f"Malformed URN extension URI '{cleaned}'")
    else:
        parsed = urlparse(cleaned)
        if parsed.scheme != "https" or not parsed.netloc:
            raise A2AExtensionError(f"HTTP extension URI must use https:// with a host: '{cleaned}'")

    version: Optional[Tuple[int, int, int]] = None
    family = cleaned
    m = VERSION_SUFFIX_RE.search(cleaned)
    if m:
        version = (int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0))
        family = cleaned[: m.start()]

    return ParsedExtensionUri(raw_uri=cleaned, family_uri=family, version=version)


def extract_card_extensions(agent_card: Dict[str, Any]) -> List[A2AExtensionSpec]:
    """Extract normalized A2AExtensionSpec entries from an AgentCard dict."""
    if not isinstance(agent_card, dict):
        raise A2AExtensionError("AgentCard must be a JSON object")

    caps = agent_card.get("capabilities") or {}
    if not isinstance(caps, dict):
        raise A2AExtensionError("AgentCard.capabilities must be a JSON object")

    raw_exts = caps.get("extensions") or []
    if not isinstance(raw_exts, list):
        raise A2AExtensionError("AgentCard.capabilities.extensions must be a list")

    specs: List[A2AExtensionSpec] = []
    for entry in raw_exts:
        if not isinstance(entry, dict) or "uri" not in entry:
            raise A2AExtensionError("Each extension entry must be an object with 'uri'")
        parsed = parse_extension_uri(entry["uri"])
        params = entry.get("params") or {}
        if not isinstance(params, dict):
            raise A2AExtensionError(f"Extension '{parsed.raw_uri}' params must be an object")
        specs.append(
            A2AExtensionSpec(
                uri=parsed.raw_uri,
                family_uri=parsed.family_uri,
                version=parsed.version,
                required=bool(entry.get("required", False)),
                params=dict(params),
                description=str(entry.get("description", "")),
            )
        )
    return specs


def _versions_compatible(server_ver: Optional[Tuple[int, int, int]], client_ver: Optional[Tuple[int, int, int]]) -> bool:
    if server_ver is None or client_ver is None:
        return server_ver == client_ver
    return server_ver[0] == client_ver[0] and client_ver >= server_ver


def negotiate_a2a_extensions(
    agent_card: Dict[str, Any],
    client_extensions: Sequence[str],
    client_params: Optional[Dict[str, Dict[str, Any]]] = None,
) -> A2AExtensionNegotiationResult:
    """Negotiate client X-A2A-Extensions URIs against an AgentCard's capabilities.extensions."""
    agent_name = str(agent_card.get("name", "unnamed-agent"))
    specs = extract_card_extensions(agent_card)
    client_parsed = [parse_extension_uri(u) for u in client_extensions]
    client_by_family: Dict[str, ParsedExtensionUri] = {p.family_uri: p for p in client_parsed}
    spec_families = {s.family_uri for s in specs}

    active_uris: List[str] = []
    missing_required: List[str] = []
    version_mismatches: List[str] = []
    resolved_params: Dict[str, Dict[str, Any]] = {}

    for spec in specs:
        c_match = client_by_family.get(spec.family_uri)
        if c_match is None:
            if spec.required:
                missing_required.append(spec.uri)
            continue

        if not _versions_compatible(spec.version, c_match.version):
            version_mismatches.append(f"{spec.uri} requires >= {spec.version} same-major, got {c_match.raw_uri}")
            continue

        active_uris.append(spec.uri)
        merged_p = dict(spec.params)
        if client_params and c_match.raw_uri in client_params:
            merged_p.update(client_params[c_match.raw_uri])
        resolved_params[spec.uri] = merged_p

    unsupported = tuple(p.raw_uri for p in client_parsed if p.family_uri not in spec_families)
    compatible = not missing_required and not version_mismatches
    return A2AExtensionNegotiationResult(
        compatible=compatible,
        agent_name=agent_name,
        active_uris=tuple(active_uris),
        missing_required=tuple(missing_required),
        version_mismatches=tuple(version_mismatches),
        unsupported_client_uris=unsupported,
        resolved_params=resolved_params,
    )


def compute_fleet_compatibility(
    agent_cards: Sequence[Dict[str, Any]],
    client_extensions: Sequence[str],
) -> FleetCompatibilityReport:
    """Evaluate extension compatibility and shared capabilities across a fleet of AgentCards."""
    if not agent_cards:
        raise A2AExtensionError("Provide at least one AgentCard to compute fleet compatibility")

    family_sets: List[Set[str]] = []
    all_required: Set[str] = set()
    incompatible: Dict[str, Tuple[str, ...]] = {}

    for card in agent_cards:
        specs = extract_card_extensions(card)
        family_sets.append({s.family_uri for s in specs})
        all_required.update(s.family_uri for s in specs if s.required)
        res = negotiate_a2a_extensions(card, client_extensions)
        if not res.compatible:
            incompatible[res.agent_name] = res.missing_required + res.version_mismatches

    common = sorted(set.intersection(*family_sets)) if family_sets else []
    return FleetCompatibilityReport(
        agent_count=len(agent_cards),
        common_families=tuple(common),
        all_required_families=tuple(sorted(all_required)),
        incompatible_agents=incompatible,
    )
