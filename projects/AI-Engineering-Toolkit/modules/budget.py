"""Process-local reservation, usage, time, and concurrency limits.

Time control is advisory: ``time_report`` / ``should_stop`` tell a cooperating
caller that the elapsed window is closing, exhausted or past the absolute
deadline. Nothing here kills a process or interrupts a model call by itself.
Unknown usage stays UNKNOWN; no token, credit or cost figure is ever fabricated.
"""

from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from math import isfinite
from threading import RLock
import time
from time import monotonic
from uuid import uuid4


METERS = ("tokens", "cost_usd", "subscription_units", "platform_credits")
UNKNOWN = "UNKNOWN"
ZERO = Decimal(0)
TIME_STATES = ("WITHIN", "CLOSING", "EXHAUSTED", "DEADLINE_PASSED")


def time_status(*, duration=None, closing_seconds=0, elapsed=0, deadline_epoch=None, now_epoch=None):
    """Pure time-window decision shared by Budget and the CLI.

    Returns state WITHIN / CLOSING / EXHAUSTED / DEADLINE_PASSED plus the
    remaining seconds of each window (None when that window is not configured).
    """
    if (any(type(v) not in (float, int) or not isfinite(v) or v < 0 for v in (elapsed, closing_seconds))
            or duration is not None and (type(duration) not in (float, int) or not isfinite(duration)
                                         or duration <= 0 or closing_seconds > duration)):
        raise ValueError("invalid time window")
    if deadline_epoch is not None and (type(deadline_epoch) not in (int, float) or not isfinite(deadline_epoch) or type(now_epoch) not in (int, float)
                                        or not isfinite(now_epoch)):
        return {"state": "UNKNOWN", "reason": "deadline_or_clock_unavailable",
                "remaining_seconds": None, "deadline_remaining_seconds": None, "can_continue": False}
    deadline_remaining = None if deadline_epoch is None else deadline_epoch - now_epoch
    remaining = None if duration is None else duration - elapsed
    if deadline_remaining is not None and deadline_remaining <= 0:
        state, reason = "DEADLINE_PASSED", "deadline_passed"
    elif remaining is not None and remaining <= 0:
        state, reason = "EXHAUSTED", "time_exhausted"
    elif (remaining is not None and remaining <= closing_seconds) or (
            deadline_remaining is not None and deadline_remaining <= closing_seconds):
        state, reason = "CLOSING", "closing_window"
    else:
        state, reason = "WITHIN", "within_budget"
    return {"state": state, "reason": reason, "remaining_seconds": remaining,
            "deadline_remaining_seconds": deadline_remaining,
            "can_continue": state in ("WITHIN", "CLOSING")}


def evaluate_time_spec(spec, *, now_epoch=None):
    """Evaluate a small JSON time-budget document used by the real CLI entry."""
    if not isinstance(spec, dict):
        raise ValueError("time budget spec must be an object")
    task_id = spec.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        raise ValueError("task_id is required")
    duration, closing = spec.get("duration_seconds"), spec.get("closing_seconds", 0)
    elapsed = spec.get("elapsed_seconds", 0)
    for key in ("deadline_epoch", "absolute_deadline_epoch", "elapsed_seconds", "duration_seconds", "closing_seconds"):
        if key in spec and spec[key] is None:
            raise ValueError("null " + key)
    deadline = spec.get("deadline_epoch", spec.get("absolute_deadline_epoch"))
    if spec.get("absolute_deadline_epoch", deadline) != deadline:
        raise ValueError("conflicting deadlines")
    for name, value in (("duration_seconds", duration), ("closing_seconds", closing), ("elapsed_seconds", elapsed)):
        if value is not None and (type(value) not in (int, float) or not isfinite(value) or value < 0):
            raise ValueError(f"invalid {name}")
    if duration is not None and duration <= 0:
        raise ValueError("duration_seconds must be positive")
    if closing and (duration is None or closing > duration):
        raise ValueError("closing_seconds requires a duration and must not exceed it")
    if deadline is not None and (type(deadline) not in (int, float) or not isfinite(deadline)):
        raise ValueError("invalid deadline_epoch")
    if deadline is not None:
        now_epoch = time.time() if now_epoch is None else now_epoch
    report = time_status(duration=duration or None, closing_seconds=closing or 0, elapsed=elapsed,
                         deadline_epoch=deadline, now_epoch=now_epoch)
    return {"task_id": task_id, "elapsed_seconds": elapsed,
            "duration_seconds": duration if duration is not None else UNKNOWN,
            "closing_seconds": closing, "deadline_epoch": deadline if deadline is not None else UNKNOWN,
            **report}



def _amounts(values):
    result = {}
    for meter, value in values.items():
        if meter not in METERS:
            raise ValueError("unknown meter: " + meter)
        if value is None or value == UNKNOWN:
            result[meter] = None
            continue
        try:
            quantity = Decimal(str(value))
        except InvalidOperation as error:
            raise ValueError("invalid usage amount") from error
        if not quantity.is_finite() or quantity < 0 or (
                meter == "tokens" and quantity != quantity.to_integral_value()):
            raise ValueError("usage must be finite and nonnegative, with whole tokens")
        result[meter] = quantity
    return result


def _serialize(values):
    return {key: str(value) if value is not None else UNKNOWN for key, value in values.items()}


@dataclass
class Reservation:
    ok: bool
    reason: str
    lease_id: str | None = None


class Budget:
    def __init__(self, task_id, *, limits, agent_limits=None, reserve=None, duration=None,
                 closing_seconds=0, slots=1, resource_minimums=None, clock=monotonic, emit=None,
                 deadline_epoch=None, wall_clock=time.time):
        self.task_id, self.clock, self.emit = task_id, clock, emit
        if deadline_epoch is not None and (type(deadline_epoch) not in (int, float)
                                            or not isfinite(deadline_epoch)):
            raise ValueError("deadline_epoch must be a finite epoch timestamp")
        self.deadline_epoch, self.wall_clock = deadline_epoch, wall_clock
        self.limits = _amounts(limits)
        self.agent_limits = {key: _amounts(value) for key, value in (agent_limits or {}).items()}
        self.reserve = _amounts(reserve or {})
        for key, amount in self.reserve.items():
            limit = self.limits.get(key)
            if limit is None or amount is None or amount > limit:
                raise ValueError("closing reserve requires a sufficient known total limit")
        if (type(slots) is not int or slots < 1 or type(closing_seconds) not in (int, float) or not isfinite(closing_seconds)
                or closing_seconds < 0 or (duration is None and closing_seconds)
                or (duration is not None and (type(duration) not in (int, float) or not isfinite(duration) or duration <= 0
                                              or closing_seconds > duration))):
            raise ValueError("invalid concurrency or time limit")
        self.slot_limit = self.slot_maximum = slots
        self.duration, self.closing_seconds = duration, closing_seconds
        self.started = clock()
        self.resource_minimums = dict(resource_minimums or {})
        if any(type(value) not in (int, float) or not isfinite(value) or value < 0
               for value in self.resource_minimums.values()):
            raise ValueError("invalid resource threshold")
        self._resource_block = "resource_unverified" if self.resource_minimums else ""
        self._usage = {}
        self._leases = {}
        self._lock = RLock()

    def _event(self, action, status, **details):
        if self.emit:
            self.emit(self.task_id, action, status, **details)

    def _total(self, meter, agent=None):
        amounts = [usage[meter] for name, usage in self._usage.items()
                   if agent is None or name == agent]
        return None if None in amounts else sum(amounts, ZERO)

    def _policy(self, agent, estimate, closing, *, after_settlement=False):
        if self.deadline_epoch is not None and not after_settlement:
            now = self.wall_clock()
            if type(now) not in (int, float) or not isfinite(now) or now >= self.deadline_epoch:
                return "deadline_passed_or_unknown"
            if not closing and now >= self.deadline_epoch - self.closing_seconds:
                return "time_reserved_for_closing"
        if self._resource_block and not after_settlement:
            return self._resource_block
        elapsed = self.clock() - self.started
        if self.duration is not None and not after_settlement:
            if elapsed >= self.duration:
                return "time_exhausted"
            if not closing and elapsed >= self.duration - self.closing_seconds:
                return "time_reserved_for_closing"
        if len(self._leases) >= self.slot_limit and not after_settlement:
            return "no_slot"

        for limits, owner, label in ((self.limits, None, "total"),
                                     (self.agent_limits.get(agent, {}), agent, "agent")):
            for meter, limit in limits.items():
                used = self._total(meter, owner)
                pending = [values.get(meter) for name, values in self._leases.values()
                           if owner is None or name == owner]
                request = estimate.get(meter)
                if limit is None or used is None or request is None or None in pending:
                    return f"{label}_{meter}_unknown"
                projected = used + sum(pending, ZERO) + request
                if projected > limit:
                    return f"{label}_{meter}_exhausted"
                if owner is None and not closing and projected > limit - self.reserve.get(meter, ZERO):
                    return f"{label}_{meter}_reserved_for_closing"
        return ""

    def update_resources(self, sample):
        with self._lock:
            self._resource_block = ""
            for key, minimum in self.resource_minimums.items():
                value = sample.get(key)
                if type(value) not in (int, float) or not isfinite(value) or value < 0:
                    self._resource_block = f"resource_unknown:{key}"
                    break
                if value < minimum:
                    self._resource_block = f"resource_below_threshold:{key}"
                    break
            result = {"ok": not self._resource_block, "reason": self._resource_block}
            self._event("resource_check", "PASS" if result["ok"] else "BLOCKED", **result)
            return result

    def downgrade(self, slots):
        with self._lock:
            if type(slots) is not int or not 1 <= slots <= self.slot_limit:
                raise ValueError("downgrade must preserve or decrease the positive slot limit")
            self.slot_limit = slots
            self._event("concurrency_downgrade", "PASS", slots=slots)

    def acquire(self, agent, estimate, *, closing=False):
        if not isinstance(agent, str) or not agent.strip():
            raise ValueError("agent must be a non-empty identifier")
        requested = _amounts(estimate)
        # Every lease needs estimates for meters tracked by any total limit.
        with self._lock:
            reason = self._policy(agent, requested, closing)
            if reason:
                self._event("budget_denied", "BLOCKED", agent=agent, reason=reason)
                return Reservation(False, reason)
            lease_id = uuid4().hex
            try:
                self._leases[lease_id] = (agent, requested)
                self._event("lease_acquired", "PASS", agent=agent, lease_id=lease_id,
                            closing=closing, estimate=_serialize(requested))
                return Reservation(True, "admitted", lease_id)
            except BaseException:
                # The caller cannot settle a lease it never received.
                self._leases.pop(lease_id, None)
                raise

    def settle(self, lease_id, actual, *, outcome="completed"):
        recorded = _amounts(actual)
        with self._lock:
            if lease_id not in self._leases:
                return {"ok": False, "reason": "unknown_or_released_lease"}
            agent, _ = self._leases.pop(lease_id)
            usage = self._usage.setdefault(agent, dict.fromkeys(METERS, ZERO))
            for meter in METERS:
                amount = recorded.get(meter)
                usage[meter] = None if amount is None or usage[meter] is None else usage[meter] + amount
            reason = self._policy(agent, dict.fromkeys(METERS, ZERO), True, after_settlement=True)
            result = {"ok": True, "reason": reason or "released"}
            try:
                self._event("lease_released", "BLOCKED" if reason else "PASS", agent=agent,
                            lease_id=lease_id, actual=_serialize({key: recorded.get(key) for key in METERS}),
                            outcome=outcome, reason=reason)
            except Exception:
                result["audit_status"] = "FAIL"
            return result

    def reclaim(self, lease_id, *, confirmed_ended):
        if confirmed_ended is not True:
            return {"ok": False, "reason": "termination_unconfirmed"}
        return self.settle(lease_id, {}, outcome="reclaimed_usage_unknown")

    @contextmanager
    def lease(self, agent, estimate, *, closing=False):
        reservation = self.acquire(agent, estimate, closing=closing)
        try:
            yield reservation
        finally:
            if reservation.ok:
                self.reclaim(reservation.lease_id, confirmed_ended=True)

    def snapshot(self):
        with self._lock:
            return {
                "totals": _serialize({meter: self._total(meter) for meter in METERS}),
                "agents": {agent: _serialize(usage) for agent, usage in self._usage.items()},
                "limits": _serialize({key: self.limits.get(key) for key in METERS}),
                "closing_reserve": _serialize(self.reserve),
                "elapsed_seconds": self.clock() - self.started,
                "duration_seconds": self.duration if self.duration is not None else UNKNOWN,
                "closing_seconds": self.closing_seconds,
                "deadline_epoch": self.deadline_epoch if self.deadline_epoch is not None else UNKNOWN,
                "active_slots": len(self._leases), "slot_limit": self.slot_limit,
                "resource_block": self._resource_block,
            }

    def time_report(self, now_epoch=None):
        """Advisory wall-clock/elapsed state; callers decide whether to stop."""
        report = time_status(duration=self.duration, closing_seconds=self.closing_seconds,
                             elapsed=self.clock() - self.started, deadline_epoch=self.deadline_epoch,
                             now_epoch=self.wall_clock() if now_epoch is None else now_epoch)
        self._event("time_check", "PASS" if report["can_continue"] else "BLOCKED", **report)
        return report

    def should_stop(self, now_epoch=None):
        """True when the elapsed window is exhausted or the absolute deadline passed."""
        return not self.time_report(now_epoch=now_epoch)["can_continue"]


class Window:
    """Absolute non-renewable window. Each intent reserves one sequential operation."""
    def __init__(self, record, budget, now):
        self.start, self.end = record["effective_at"], record["deadline"]
        self.closing = budget["closing_minutes"] * 60
        self.duration = self.end - self.start
        if not (0 < self.duration <= record["budget_limit"] <= budget["duration_minutes"] * 60
                and 0 <= self.closing < self.duration):
            raise ValueError("window_mismatch")
        for key in ("deadline_epoch", "absolute_deadline_epoch"):
            if key in budget and self.end > budget[key]:
                raise ValueError("deadline_extension")
        self.check(now)

    def check(self, now):
        state = time_status(duration=self.duration, closing_seconds=self.closing,
                            elapsed=max(0, now-self.start), deadline_epoch=self.end, now_epoch=now)
        if now < self.start or state["state"] != "WITHIN" or now >= self.end-self.closing:
            raise ValueError("outside_work_window")

    def reserve(self, previous, index, now):
        self.check(now)
        if type(index) is not int or len(previous) != index:
            raise ValueError("reservation_sequence")
        last = self.start
        for i, item in enumerate(previous):
            if (item["index"] != i or item["deadline"] != self.end or item["start"] != self.start
                    or not last <= item["reserved"] <= item["finished"] <= now
                    or item["reserved"] >= self.end - self.closing
                    or item["elapsed"] != item["finished"] - self.start
                    or item["remaining"] != self.end - item["finished"]):
                raise ValueError("continuity_lost")
            last = item["finished"]
        return dict(index=index, start=self.start, deadline=self.end, reserved=now)

    def settle(self, lease, now):
        if (lease.get("settled") or lease["start"] != self.start or lease["deadline"] != self.end
                or not self.start <= lease["reserved"] <= now < self.end
                or lease["reserved"] >= self.end-self.closing):
            raise ValueError("settlement_rejected")
        lease["settled"] = True
        return dict(index=lease["index"], reserved=lease["reserved"], finished=now,
                    elapsed=now-self.start, remaining=self.end-now, start=self.start,
                    deadline=self.end, settlement="CLOSING" if now >= self.end-self.closing else "WORK")
