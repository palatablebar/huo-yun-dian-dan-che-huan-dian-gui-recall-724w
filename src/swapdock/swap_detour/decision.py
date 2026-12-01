from ..semantics import count, outcome, search_window


def choose_routes(rows):
    disabled = {line['dock'] for line in rows if not line['enabled']}
    directions = {}
    for entry in sorted(rows, key=lambda line: (line['entrance_km'], line['id'])):
        if entry['dock'] not in disabled and entry['entrance_km'] >= 0:
            directions.setdefault(entry['dock'], entry)
    return directions


def evaluate(rows, request, upstream, at):
    supply = upstream['cabinet_shutdowns']
    range_km = search_window(request)
    candidates = choose_routes(rows)
    limit = count(request, 'limit', 3, upper=10)
    reasons, choices = dict(supply['reasons']), []
    for dock in supply['items']:
        path = candidates.get(dock)
        if not path:
            reasons[dock] = 'entry_directions_unavailable'
            continue
        distance = supply['distance'][dock] + path['entrance_km']
        if distance > range_km:
            reasons[dock] = 'walk_up_outside_range'
            continue
        choices.append({'dock': dock, 'entrance': path['entrance'], 'km': round(distance, 2), 'charged_packs': supply['stock'][dock]})
    pool = choices
    choices = choices[:limit]
    return outcome([row['dock'] for row in choices], reasons=reasons, directions=choices, pool=pool)
