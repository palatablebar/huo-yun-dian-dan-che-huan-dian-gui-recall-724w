from collections import defaultdict

from ..semantics import count, outcome, text


def charge_inventory(rows, family, voltage, floor):
    available = defaultdict(int)
    charge = {}
    for pack in rows:
        if pack['family'] != family or pack['voltage'] != voltage:
            continue
        if floor <= pack['charge'] <= 100 and pack['slots'] > 0:
            available[pack['dock']] += pack['slots']
            charge[pack['dock']] = max(charge.get(pack['dock'], 0), pack['charge'])
    return available, charge


def evaluate(rows, request, upstream, at):
    path = upstream['partner_network']
    family = text(request, 'battery')
    voltage = count(request, 'voltage', 48, lower=12, upper=100)
    floor = count(request, 'min_charge', 65, lower=1, upper=100)
    available, charge = charge_inventory(rows, family, voltage, floor)
    selected, reasons = {}, dict(path['reasons'])
    for dock in path['items']:
        if available[dock] > 0:
            selected[dock] = available[dock]
        else:
            reasons[dock] = 'no_compatible_pack'
    return outcome(selected, reasons=reasons, stock=selected, distance=path['along'], charge=charge)
