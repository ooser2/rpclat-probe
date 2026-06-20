from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path
from typing import Callable

from .models import Endpoint, EndpointReport, Sample

Transport = Callable[[str, dict, float], tuple[dict, float]]

BLOCK_NUMBER_REQUEST = {
    'jsonrpc': '2.0',
    'id': 1,
    'method': 'eth_blockNumber',
    'params': [],
}


def parse_block_number(value: object) -> int | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text.startswith('0x'):
        return None
    try:
        return int(text, 16)
    except ValueError:
        return None


def read_endpoints(path: Path) -> list[Endpoint]:
    endpoints: list[Endpoint] = []
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        endpoints.append(Endpoint(url=line))
    return endpoints


def http_transport(url: str, payload: dict, timeout: float) -> tuple[dict, float]:
    body = json.dumps(payload).encode('utf-8')
    request = urllib.request.Request(
        url,
        data=body,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read().decode('utf-8')
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    return json.loads(raw), elapsed_ms


def probe_endpoint(
    endpoint: Endpoint,
    samples: int,
    timeout: float = 5.0,
    transport: Transport | None = None,
) -> EndpointReport:
    if samples <= 0:
        raise ValueError('samples must be positive')
    active_transport = transport or http_transport
    results: list[Sample] = []
    for _ in range(samples):
        try:
            payload, latency_ms = active_transport(
                endpoint.url, BLOCK_NUMBER_REQUEST, timeout
            )
            block_number = parse_block_number(payload.get('result'))
            results.append(
                Sample(latency_ms=latency_ms, block_number=block_number)
            )
        except Exception as exc:
            results.append(
                Sample(
                    latency_ms=0.0,
                    block_number=None,
                    ok=False,
                    error=type(exc).__name__,
                )
            )
    return EndpointReport(endpoint=endpoint, samples=results)


def probe_endpoints(
    endpoints: list[Endpoint],
    samples: int,
    timeout: float = 5.0,
    transport: Transport | None = None,
) -> list[EndpointReport]:
    return [
        probe_endpoint(endpoint, samples, timeout, transport)
        for endpoint in endpoints
    ]
