from collections import defaultdict

from .contracts import seconds_until
from ..semantics import outcome


def telemetry(rows, at):
    reports = defaultdict(list)
    for report in rows:
        if 0 <= seconds_until(at, report['checked']) < 1800:
            reports[report['dock']].append(report)
    verdicts = {}
    for dock, history in reports.items():
        latest = max(line['checked'] for line in history)
        verdicts[dock] = all(line['operating'] for line in history if line['checked'] == latest)
    return verdicts


def evaluate(rows, request, upstream, at):
    supply = upstream['battery_profiles']
    heartbeat = telemetry(rows, at)
    safe, reasons = [], dict(supply['reasons'])
    for dock in supply['items']:
        if heartbeat.get(dock):
            safe.append(dock)
        else:
            reasons[dock] = 'closed_or_conflicting' if dock in heartbeat else 'cabinet_state_expired'
    return outcome(safe, reasons=reasons, distance=supply['distance'], stock=supply['stock'])
