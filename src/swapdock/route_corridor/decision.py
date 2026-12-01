from ..semantics import number, outcome, text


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
    distance = number(request, 'range_km', upper=250)
    paid = request.get('allow_toll', False) is True
    approach, reasons = {}, {}
    for row in rows:
        if row['route'] != route:
            continue
        cost, issue = drive_budget(row, mileage, distance, paid)
        segment = row['segment']
        if issue:
            reasons[segment] = issue
        else:
            approach[segment] = min(approach.get(segment, cost), cost)
    for segment in approach:
        reasons.pop(segment, None)
    return outcome(sorted(approach), reasons=reasons, approach=approach, remaining=distance)
