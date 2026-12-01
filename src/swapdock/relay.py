from .semantics import number, text

EPSILON = 1e-9


def candidates(context, mileage, pack_range):
    corridor = context['route_corridor']
    nearby = context['dock_nearby']
    profiles = context['battery_profiles']
    detour = context['swap_detour']
    docks = {}
    for entry in detour['pool']:
        dock = entry['dock']
        segment = nearby['dock_segment'].get(dock)
        if segment is None or segment not in corridor['segment_km']:
            continue
        charge = profiles['charge'].get(dock)
        if charge is None:
            continue
        position = max(corridor['segment_km'][segment], mileage)
        access = max(0.0, entry['km'] - (position - mileage))
        docks[dock] = {
            'dock': dock,
            'entrance': entry['entrance'],
            'position': position,
            'access': access,
            'charged_packs': entry['charged_packs'],
            'range': pack_range * charge / 100,
        }
    return docks


def reachable(ordered, mileage, current):
    reach = []
    for j, dock in enumerate(ordered):
        best = None
        leg = dock['position'] - mileage + dock['access']
        if leg <= current + EPSILON:
            best = (dock['access'], 1, (dock['dock'],))
        for i in range(j):
            if reach[i] is None:
                continue
            previous = ordered[i]
            if dock['position'] <= previous['position']:
                continue
            leg = dock['position'] - previous['position'] + dock['access']
            if leg <= previous['range'] + EPSILON:
                cost = (reach[i][0] + dock['access'], reach[i][1] + 1, reach[i][2] + (dock['dock'],))
                if best is None or cost < best:
                    best = cost
        reach.append(best)
    return reach


def plan_route(context, request):
    order = text(request, 'order')
    trip = number(request, 'trip_km', upper=1000)
    pack = number(request, 'pack_range_km', upper=250)
    mileage = number(request, 'mileage', upper=1000)
    current = number(request, 'range_km', upper=250)
    destination = mileage + trip
    docks = {key: dock for key, dock in candidates(context, mileage, pack).items()
             if dock['position'] <= destination}
    ordered = sorted(docks.values(), key=lambda dock: (dock['position'], dock['dock']))
    reach = reachable(ordered, mileage, current)
    final = None
    if trip <= current + EPSILON:
        final = (0.0, 0, ())
    for dock, cost in zip(ordered, reach):
        if cost is None:
            continue
        if destination - dock['position'] <= dock['range'] + EPSILON and (final is None or cost < final):
            final = cost
    plan = {'order': order, 'trip_km': trip, 'destination_km': round(destination, 2),
            'range_km': current, 'pack_range_km': pack}
    if final is not None:
        segments, last = segments_for(ordered, mileage, final[2])
        remaining = dock_range(ordered, final[2]) if final[2] else current
        plan.update({'status': 'complete', 'swaps': len(final[2]), 'detour_km': round(final[0], 2),
                     'segments': segments,
                     'arrival': {'ride_km': round(destination - last, 2),
                                 'range_left_km': round(remaining - (destination - last), 2)}})
        return plan
    anchors = [(min(mileage + current, destination), 0.0, 0, ())]
    for dock, cost in zip(ordered, reach):
        if cost is not None:
            anchors.append((min(dock['position'] + dock['range'], destination), cost[0], cost[1], cost[2]))
    frontier = max(anchor[0] for anchor in anchors)
    _, detour, _, path = min((anchor for anchor in anchors if anchor[0] == frontier),
                             key=lambda anchor: (anchor[1], anchor[2], anchor[3]))
    segments, _ = segments_for(ordered, mileage, path)
    plan.update({'status': 'incomplete', 'swaps': len(path), 'detour_km': round(detour, 2),
                 'segments': segments,
                 'gap': {'stalled_km': round(frontier, 2), 'destination_km': round(destination, 2),
                         'short_by_km': round(destination - frontier, 2)}})
    return plan


def dock_range(ordered, path):
    return next(dock['range'] for dock in ordered if dock['dock'] == path[-1])


def segments_for(ordered, mileage, path):
    by_dock = {dock['dock']: dock for dock in ordered}
    segments = []
    previous = mileage
    for leg_number, key in enumerate(path, 1):
        dock = by_dock[key]
        ride = dock['position'] - previous + dock['access']
        segments.append({'leg': leg_number, 'dock': key, 'entrance': dock['entrance'],
                         'position_km': round(dock['position'], 2), 'ride_km': round(ride, 2),
                         'range_after_km': round(dock['range'], 2), 'charged_packs': dock['charged_packs']})
        previous = dock['position']
    return segments, previous
