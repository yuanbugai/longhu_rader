"""局域网（手机）访问辅助：配对码与本机 IP。"""

from __future__ import annotations

import ipaddress
import os
import secrets
import socket
from pathlib import Path

from .config import ACCESS_TOKEN_PATH

TOKEN_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
TOKEN_LENGTH = 10


def access_token_from_env() -> str | None:
    value = str(os.environ.get("LHB_ACCESS_TOKEN") or "").strip()
    return value or None


def token_is_fixed() -> bool:
    return access_token_from_env() is not None


def generate_access_token(length: int = TOKEN_LENGTH) -> str:
    return "".join(secrets.choice(TOKEN_ALPHABET) for _ in range(length))


def load_or_create_access_token(force: bool = False) -> str:
    """读取持久化配对码；环境变量优先，其次 data/access_token.txt。"""

    fixed = access_token_from_env()
    if fixed:
        return fixed
    path: Path = ACCESS_TOKEN_PATH
    if not force and path.exists():
        try:
            existing = path.read_text(encoding="utf-8").strip()
            if 6 <= len(existing) <= 128:
                return existing
        except OSError:
            pass
    token = generate_access_token()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token, encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return token


def is_loopback(address: str | None) -> bool:
    raw = str(address or "").split("%", 1)[0]
    try:
        ip = ipaddress.ip_address(raw)
    except ValueError:
        return raw in {"localhost", "127.0.0.1", "::1"}
    if ip.is_loopback:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        return ip.ipv4_mapped.is_loopback
    return False


def local_ipv4_addresses() -> list[str]:
    found: list[str] = []

    def add(value: str) -> None:
        try:
            addr = ipaddress.ip_address(value)
        except ValueError:
            return
        if (
            addr.version != 4
            or addr.is_loopback
            or addr.is_link_local
            or addr.is_unspecified
            or addr.is_multicast
        ):
            return
        if value not in found:
            found.append(value)

    probe = None
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.settimeout(0.25)
        probe.connect(("8.8.8.8", 80))
        add(probe.getsockname()[0])
    except OSError:
        pass
    finally:
        if probe is not None:
            probe.close()

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            add(str(info[4][0]))
    except OSError:
        pass

    # 保持发现顺序：默认路由使用的地址优先，其余网卡（VPN / Tailscale 等）随后。
    # 这样二维码默认指向最可能被手机访问到的家庭/办公 Wi-Fi 地址。
    return found
