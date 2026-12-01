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
        else:
            distances[key] = min(distances.get(key, km), km)
    return distances, {key: reason for key, reason in dropped.items() if key not in distances}


def evaluate(rows, request, upstream, at):
    corridor = upstream['route_corridor']
    proximity, filtered = closest_docks(rows, corridor)
    ranked = sorted(proximity, key=lambda key: (proximity[key], key))
    return outcome(ranked, reasons={**corridor['reasons'], **filtered}, distance=proximity,
                   approach=corridor['approach'], remaining=corridor['remaining'])
