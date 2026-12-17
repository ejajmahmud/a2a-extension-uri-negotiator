"""A2A Extension URI Negotiator: resolves A2A extension URIs, required flags, and fleet compatibility."""
from .core import (
    A2AExtensionError,
    A2AExtensionNegotiationResult,
    A2AExtensionSpec,
    FleetCompatibilityReport,
    compute_fleet_compatibility,
    negotiate_a2a_extensions,
    parse_extension_uri,
)

__version__ = "0.1.0"
__all__ = [
    "A2AExtensionError",
    "A2AExtensionNegotiationResult",
    "A2AExtensionSpec",
    "FleetCompatibilityReport",
    "compute_fleet_compatibility",
    "negotiate_a2a_extensions",
    "parse_extension_uri",
]
