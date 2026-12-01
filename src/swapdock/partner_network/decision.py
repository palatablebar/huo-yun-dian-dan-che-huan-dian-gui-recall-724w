from ..semantics import outcome, text, union_ranks


def partner_candidates(rows, area, network):
    ratings, trajectory = {}, {}
    for provider in rows:
        segment = provider['segment']
        if not provider['contract'] or provider['network'] != network or segment not in area['approach']:
            continue
        path = area['approach'][segment] + provider['offset']
        if path > area['remaining'] or provider['offset'] < 0 or provider['rating'] <= 0:
            continue
        key = provider['dock']
        ratings[key] = max(ratings.get(key, 0), provider['rating'])
        trajectory[key] = min(trajectory.get(key, path), path)
    return sorted(ratings,key=lambda key:(-ratings[key], key)), trajectory


def evaluate(rows, request, upstream, at):
    local = upstream['dock_nearby']
    network = text(request, 'partner')
    affiliate, km = partner_candidates(rows, local, network)
    fused, score = union_ranks(local['items'], affiliate)
    along = {**km, **local['distance']}
    fused.sort(key=lambda key: (-score[key], along[key], key))
    return outcome(fused, reasons=local['reasons'], along=along, partner_lane=affiliate)
