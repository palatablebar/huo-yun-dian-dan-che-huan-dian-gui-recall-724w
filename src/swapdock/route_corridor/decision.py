from ..semantics import number, outcome, search_window, text


def drive_budget(record, mileage, distance, paid):
    if record['stop_km'] < mileage:
        return None, 'already_passed'
    if record['stop_km'] <= record['start_km'] or record['detour'] < 0:
        return None, 'invalid_road_segment'
    if record['toll'] and not paid:
        return None, 'outside_toll_permission'
    cost = max(0, record['start_km']-mileage) + record['detour']
    if cost > distance:
        return None, 'insufficient_range'
    return cost, None


def evaluate(rows, request, upstream, at):
    route = text(request, 'route')
    mileage = number(request, 'mileage', upper=1000)
    distance = search_window(request)
    paid = request.get('allow_toll', False) is True
    approach, reasons = {}, {}
    for row in rows:
        if row['route'] != route:
            continue
        cost, issue = drive_budget(row, mileage, distance, paid)
        segment = row['segment']
        if issue:
            reasons[segment] = issue
        elif segment not in approach or cost < approach[segment][0]:
            approach[segment] = (cost, row['start_km'], row['detour'])
    for segment in approach:
        reasons.pop(segment, None)
    return outcome(sorted(approach), reasons=reasons,
                   approach={segment: cost for segment, (cost, _, _) in approach.items()},
                   remaining=distance,
                   segment_km={segment: start for segment, (_, start, _) in approach.items()},
                   segment_detour={segment: detour for segment, (_, _, detour) in approach.items()})
