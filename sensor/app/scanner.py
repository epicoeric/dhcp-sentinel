from __future__ import annotations

import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from core.app.config import DetectorConfig


def _random_mac() -> str:
    octets = [0x02, random.randint(0, 255), random.randint(0, 255), random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)]
    return ":".join(f"{octet:02x}" for octet in octets)


def _decode_option_bytes(value: bytes) -> str:
    for encoding in ("utf-8", "latin-1"):
        try:
            return value.decode(encoding)
        except UnicodeDecodeError:
            continue
    return value.hex()


def _normalize_option_value(value: Any) -> Any:
    if isinstance(value, bytes):
        return _decode_option_bytes(value)
    if isinstance(value, list):
        return [_normalize_option_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_normalize_option_value(item) for item in value)
    if isinstance(value, dict):
        return {str(key): _normalize_option_value(item) for key, item in value.items()}
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _option_map(options: list[Any]) -> dict[str, Any]:
    mapped: dict[str, Any] = {}
    for option in options:
        if isinstance(option, tuple) and len(option) == 2:
            key, value = option
            mapped[str(key)] = _normalize_option_value(value)
    return mapped


def _extract_response(packet: Any, interface: str) -> Optional[dict[str, Any]]:
    try:
        from scapy.all import BOOTP, DHCP, Ether, IP  # type: ignore
    except ImportError as exc:
        raise RuntimeError("scapy_not_installed") from exc

    if not packet.haslayer(DHCP) or not packet.haslayer(BOOTP):
        return None

    dhcp_options = _option_map(packet[DHCP].options)
    message_type = dhcp_options.get("message-type")
    if message_type not in {2, "offer", b"offer"}:
        return None

    ethernet = packet.getlayer(Ether)
    ip = packet.getlayer(IP)
    bootp = packet[BOOTP]
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "interface": interface,
        "source_ip": getattr(ip, "src", None),
        "source_mac": getattr(ethernet, "src", None),
        "server_identifier": dhcp_options.get("server_id") or dhcp_options.get("server_identifier"),
        "message_type": "offer",
        "transaction_id": hex(getattr(bootp, "xid", 0)),
        "offered_ip": getattr(bootp, "yiaddr", None),
        "options": dhcp_options,
    }


def _discover_packet(interface: str, client_mac: str, transaction_id: int) -> Any:
    try:
        from scapy.all import BOOTP, DHCP, Ether, IP, UDP  # type: ignore
    except ImportError as exc:
        raise RuntimeError("scapy_not_installed") from exc

    mac_bytes = bytes.fromhex(client_mac.replace(":", ""))
    return (
        Ether(dst="ff:ff:ff:ff:ff:ff", src=client_mac)
        / IP(src="0.0.0.0", dst="255.255.255.255")
        / UDP(sport=68, dport=67)
        / BOOTP(chaddr=mac_bytes, xid=transaction_id, flags=0x8000)
        / DHCP(
            options=[
                ("message-type", "discover"),
                ("param_req_list", [1, 3, 6, 15, 28, 51, 58, 59]),
                "end",
            ]
        )
    )


def run_live_scan(config: DetectorConfig) -> dict[str, Any]:
    try:
        from scapy.all import AsyncSniffer, conf, sendp  # type: ignore
    except ImportError as exc:
        raise RuntimeError("scapy_not_installed") from exc

    conf.checkIPaddr = False
    started_at = datetime.now(timezone.utc)
    transaction_id = random.randint(1, 0xFFFFFFFF)
    client_mac = _random_mac()
    sniffer = AsyncSniffer(iface=config.interface, filter="udp and (port 67 or port 68)", store=True)
    sniffer.start()
    time.sleep(0.15)
    sendp(_discover_packet(config.interface, client_mac, transaction_id), iface=config.interface, verbose=False)
    time.sleep(config.timeout_seconds)
    packets = sniffer.stop() or []

    responses = []
    for packet in packets:
        extracted = _extract_response(packet, config.interface)
        if extracted and extracted["transaction_id"] == hex(transaction_id):
            responses.append(extracted)

    status = "ok" if responses else "no_response"
    return {
        "sensor_id": "dhcp-sensor-host",
        "started_at": started_at.isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "interface": config.interface,
        "timeout_seconds": config.timeout_seconds,
        "retries": config.retries,
        "transaction_id": hex(transaction_id),
        "client_mac": client_mac,
        "responses": responses,
        "errors": [],
    }


def run_fixture_scan(config: DetectorConfig, fixture_path: Path) -> dict[str, Any]:
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    payload.setdefault("interface", config.interface)
    payload.setdefault("timeout_seconds", config.timeout_seconds)
    payload.setdefault("retries", config.retries)
    return payload
