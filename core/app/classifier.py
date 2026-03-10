from __future__ import annotations

from typing import Optional

from core.app.config import DetectorConfig, TrustedServer
from core.app.models import ClassificationResult, ObservedDhcpResponse


def normalize_mac(value: Optional[str]) -> Optional[str]:
    return value.lower() if value else value


def _expected_identifiers(server: TrustedServer) -> dict[str, str]:
    identifiers = {
        "source_ip": server.ip,
        "source_mac": normalize_mac(server.mac),
        "server_identifier": server.server_identifier,
    }
    return {key: value for key, value in identifiers.items() if value}


def _observed_identifiers(response: ObservedDhcpResponse) -> dict[str, str]:
    identifiers = {
        "source_ip": response.source_ip,
        "source_mac": normalize_mac(response.source_mac),
        "server_identifier": response.server_identifier,
    }
    return {key: value for key, value in identifiers.items() if value}


def classify_response(response: ObservedDhcpResponse, config: DetectorConfig) -> ClassificationResult:
    observed = _observed_identifiers(response)
    if not observed:
        return ClassificationResult(
            classification="anomaly",
            reason="insufficient_identifiers",
            severity="medium",
        )

    partial_strict_match = False
    for trusted in config.trusted_dhcp_servers:
        expected = _expected_identifiers(trusted)
        if not expected:
            continue

        matched = [key for key, value in expected.items() if observed.get(key) == value]
        missing = [key for key in expected if key not in observed]

        if config.validation_mode == "lenient" and matched:
            return ClassificationResult(
                classification="trusted",
                reason="matched_trusted_identifier",
                matched_trusted_server=trusted.name,
                severity="low",
            )

        if config.validation_mode == "strict":
            if len(matched) == len(expected):
                return ClassificationResult(
                    classification="trusted",
                    reason="matched_all_required_identifiers",
                    matched_trusted_server=trusted.name,
                    severity="low",
                )
            if matched and missing:
                partial_strict_match = True

    if config.validation_mode == "strict" and partial_strict_match:
        return ClassificationResult(
            classification="anomaly",
            reason="insufficient_identifiers_for_strict_match",
            severity="medium",
        )

    return ClassificationResult(
        classification="suspect",
        reason="server_not_in_trusted_list",
        severity="high",
    )
