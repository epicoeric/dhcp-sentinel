from core.app.classifier import classify_response
from core.app.config import DetectorConfig, TrustedServer
from core.app.models import ObservedDhcpResponse


def build_config(mode: str) -> DetectorConfig:
    return DetectorConfig(
        validation_mode=mode,
        trusted_dhcp_servers=[
            TrustedServer(
                name="trusted-1",
                ip="192.168.1.10",
                mac="00:11:22:33:44:55",
                server_identifier="192.168.1.10",
            )
        ],
    )


def test_lenient_accepts_single_matching_identifier() -> None:
    response = ObservedDhcpResponse(
        timestamp="2026-03-10T15:00:00Z",
        interface="en0",
        source_ip="192.168.1.10",
        source_mac="aa:aa:aa:aa:aa:aa",
        server_identifier=None,
        transaction_id="0x1",
    )
    result = classify_response(response, build_config("lenient"))
    assert result.classification == "trusted"


def test_strict_marks_partial_match_as_anomaly() -> None:
    response = ObservedDhcpResponse(
        timestamp="2026-03-10T15:00:00Z",
        interface="en0",
        source_ip="192.168.1.10",
        transaction_id="0x1",
    )
    result = classify_response(response, build_config("strict"))
    assert result.classification == "anomaly"
    assert result.reason == "insufficient_identifiers_for_strict_match"


def test_strict_marks_unknown_server_as_suspect() -> None:
    response = ObservedDhcpResponse(
        timestamp="2026-03-10T15:00:00Z",
        interface="en0",
        source_ip="192.168.1.200",
        source_mac="aa:bb:cc:dd:ee:ff",
        server_identifier="192.168.1.200",
        transaction_id="0x1",
    )
    result = classify_response(response, build_config("strict"))
    assert result.classification == "suspect"
