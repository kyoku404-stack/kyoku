"""Release health evaluation & regression detection thresholds."""

from __future__ import annotations


def evaluate_release_health(
    *,
    error_rate: float,
    citation_accuracy: float,
    p95_latency_ms: float,
    sample_size: int,
    min_sample_size: int = 20,
    max_error_rate: float = 0.05,
    min_citation_accuracy: float = 0.85,
    max_p95_latency_ms: float = 5000.0,
) -> tuple[bool, str]:
    """Evaluate release health using multi-metric thresholds and minimum sample size."""
    if sample_size < min_sample_size:
        return True, f"Insufficient sample size ({sample_size} < {min_sample_size}); continuing observation."

    breaches: list[str] = []
    if error_rate > max_error_rate:
        breaches.append(f"error_rate={error_rate:.2f} > {max_error_rate:.2f}")
    if citation_accuracy < min_citation_accuracy:
        breaches.append(f"citation_accuracy={citation_accuracy:.2f} < {min_citation_accuracy:.2f}")
    if p95_latency_ms > max_p95_latency_ms:
        breaches.append(f"p95_latency_ms={p95_latency_ms:.0f} > {max_p95_latency_ms:.0f}")

    if breaches:
        return False, "Regression detected: " + "; ".join(breaches)
    return True, "Release health within thresholds."
