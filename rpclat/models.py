from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Endpoint:
    url: str
    label: str = ''

    def display_name(self) -> str:
        return self.label or self.url


@dataclass(frozen=True)
class Sample:
    latency_ms: float
    block_number: int | None
    ok: bool = True
    error: str = ''


@dataclass
class EndpointReport:
    endpoint: Endpoint
    samples: list[Sample] = field(default_factory=list)

    def successful(self) -> list[Sample]:
        return [sample for sample in self.samples if sample.ok]

    def ok_count(self) -> int:
        return len(self.successful())

    def error_count(self) -> int:
        return len(self.samples) - self.ok_count()

    def latencies(self) -> list[float]:
        return [sample.latency_ms for sample in self.successful()]

    def latency_summary(self) -> dict[str, float]:
        values = self.latencies()
        if not values:
            return {}
        return {
            'min': min(values),
            'median': percentile(values, 0.5),
            'p95': percentile(values, 0.95),
            'max': max(values),
        }

    def latest_block(self) -> int | None:
        blocks = [
            sample.block_number
            for sample in self.successful()
            if sample.block_number is not None
        ]
        return max(blocks) if blocks else None

    def error_names(self) -> str:
        names = sorted(
            sample.error for sample in self.samples if not sample.ok and sample.error
        )
        return ', '.join(names)


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError('percentile needs at least one value')
    if not 0.0 <= fraction <= 1.0:
        raise ValueError('fraction must be between zero and one')
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight
