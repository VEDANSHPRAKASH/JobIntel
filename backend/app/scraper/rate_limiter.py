import asyncio
import logging
import time
from dataclasses import dataclass

logger = logging.getLogger("jobintel.rate_limiter")


@dataclass
class RateLimiterConfig:
    min_delay: float = 0.5          # seconds, floor between requests
    max_delay: float = 8.0          # seconds, ceiling after repeated failures
    initial_delay: float = 1.0
    backoff_factor: float = 2.0     # multiply delay on failure
    recovery_factor: float = 0.85   # multiply delay on success (slowly speed back up)
    failure_threshold: int = 5      # consecutive failures before the circuit opens
    open_duration: float = 30.0     # seconds the circuit stays open


class AdaptiveRateLimiter:
    
    def __init__(self, config: RateLimiterConfig | None = None):
        self.cfg = config or RateLimiterConfig()
        self.delay = self.cfg.initial_delay
        self._consecutive_failures = 0
        self._circuit_open_until: float | None = None
        self._lock = asyncio.Lock()

    async def __aenter__(self):
        await self._wait_for_circuit()
        async with self._lock:
            await asyncio.sleep(self.delay)
        return self

    async def __aexit__(self, exc_type, exc, tb):
        # exceptions bubbling through the request are treated as failures
        if exc is not None:
            self.report(success=False)
        return False

    async def _wait_for_circuit(self):
        if self._circuit_open_until and time.monotonic() < self._circuit_open_until:
            wait = self._circuit_open_until - time.monotonic()
            logger.warning("Circuit open, pausing %.1fs before retrying", wait)
            await asyncio.sleep(wait)
            self._circuit_open_until = None
            self._consecutive_failures = 0

    def report(self, success: bool) -> None:
        if success:
            self._consecutive_failures = 0
            self.delay = max(self.cfg.min_delay, self.delay * self.cfg.recovery_factor)
        else:
            self._consecutive_failures += 1
            self.delay = min(self.cfg.max_delay, self.delay * self.cfg.backoff_factor)
            if self._consecutive_failures >= self.cfg.failure_threshold:
                logger.error(
                    "%d consecutive failures, opening circuit for %.0fs",
                    self._consecutive_failures, self.cfg.open_duration,
                )
                self._circuit_open_until = time.monotonic() + self.cfg.open_duration
