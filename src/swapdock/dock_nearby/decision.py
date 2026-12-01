from ..semantics import outcome


def closest_docks(rows, corridor):
    distances = {}
    dropped = {}
    for dock in rows:
        segment = dock['segment']
        key = dock['dock']
        if segment not in corridor['approach']:
            continue
        km = corridor['approach'][segment] + dock['spur']
        if not dock['verified'] or dock['stock'] < 0 or dock['spur'] < 0:
            dropped[key] = 'unverified_local_access'
        elif km > corridor['remaining']:
            dropped[key] = 'spur_outside_range'
        elif key not in distances or km < distances[key][0]:
            distances[key] = (km, segment, dock['spur'])
    return distances, {key: reason for key, reason in dropped.items() if key not in distances}


def evaluate(rows, request, upstream, at):
    corridor = upstream['route_corridor']
    proximity, filtered = closest_docks(rows, corridor)
    ranked = sorted(proximity, key=lambda key: (proximity[key][0], key))
    return outcome(ranked, reasons={**corridor['reasons'], **filtered},
                   distance={key: km for key, (km, _, _) in proximity.items()},
                   approach=corridor['approach'], remaining=corridor['remaining'],
                   dock_segment={key: segment for key, (_, segment, _) in proximity.items()},
                   dock_spur={key: spur for key, (_, _, spur) in proximity.items()})
