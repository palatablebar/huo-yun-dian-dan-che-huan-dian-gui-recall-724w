from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def route_corridor_distribution(records):
    snapshot = {}
    route_samples = (item['route'] for item in records)
    snapshot['route'] = categories(route_samples)
    segment_samples = (item['segment'] for item in records)
    snapshot['segment'] = categories(segment_samples)
    start_km_samples = (item['start_km'] for item in records)
    snapshot['start_km'] = magnitudes(start_km_samples)
    stop_km_samples = (item['stop_km'] for item in records)
    snapshot['stop_km'] = magnitudes(stop_km_samples)
    toll_samples = (item['toll'] for item in records)
    snapshot['toll'] = toggles(toll_samples)
    detour_samples = (item['detour'] for item in records)
    snapshot['detour'] = magnitudes(detour_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=route_corridor_distribution)
    impact["prior_warnings"] = route_corridor_warnings(previous)
    impact["current_warnings"] = route_corridor_warnings(proposed)
    return impact


def route_corridor_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['start_km'] < 0 or entry['stop_km'] <= entry['start_km']:
            signals.append('backwards_route_kilometer_range')
        if entry['detour'] < 0:
            signals.append('negative_route_detour')
        if entry['segment'] == '*':
            signals.append('all_route_segments_unscoped')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def route_corridor_filters(record, query):
    if 'route' in query and record.get('route') != query['route']:
        return False
    if 'segment' in query and record.get('segment') != query['segment']:
        return False
    if 'start_km_minimum' in query:
        threshold = query['start_km_minimum']
        if 'start_km' not in record or record['start_km'] < threshold:
            return False
    if 'start_km_maximum' in query:
        threshold = query['start_km_maximum']
        if 'start_km' not in record or record['start_km'] > threshold:
            return False
    if 'stop_km_minimum' in query:
        threshold = query['stop_km_minimum']
        if 'stop_km' not in record or record['stop_km'] < threshold:
            return False
    if 'stop_km_maximum' in query:
        threshold = query['stop_km_maximum']
        if 'stop_km' not in record or record['stop_km'] > threshold:
            return False
    if 'toll' in query and record.get('toll') != query['toll']:
        return False
    if 'detour_minimum' in query:
        threshold = query['detour_minimum']
        if 'detour' not in record or record['detour'] < threshold:
            return False
    if 'detour_maximum' in query:
        threshold = query['detour_maximum']
        if 'detour' not in record or record['detour'] > threshold:
            return False
    return True


def normalize_route_corridor_filters(options):
    filters = {}
    if 'route' in options:
        filters['route'] = Field('route', 'text', True).parse(options['route'])
    if 'segment' in options:
        filters['segment'] = Field('segment', 'text', True).parse(options['segment'])
    if 'start_km_minimum' in options:
        filters['start_km_minimum'] = Field('start_km_minimum', 'decimal', True).parse(options['start_km_minimum'])
    if 'start_km_maximum' in options:
        filters['start_km_maximum'] = Field('start_km_maximum', 'decimal', True).parse(options['start_km_maximum'])
    if 'start_km_minimum' in filters and 'start_km_maximum' in filters:
        if filters['start_km_minimum'] > filters['start_km_maximum']:
            raise ValueError('start_km:invalid_range')
    if 'stop_km_minimum' in options:
        filters['stop_km_minimum'] = Field('stop_km_minimum', 'decimal', True).parse(options['stop_km_minimum'])
    if 'stop_km_maximum' in options:
        filters['stop_km_maximum'] = Field('stop_km_maximum', 'decimal', True).parse(options['stop_km_maximum'])
    if 'stop_km_minimum' in filters and 'stop_km_maximum' in filters:
        if filters['stop_km_minimum'] > filters['stop_km_maximum']:
            raise ValueError('stop_km:invalid_range')
    if 'toll' in options:
        filters['toll'] = Field('toll', 'flag', True).parse(options['toll'])
    if 'detour_minimum' in options:
        filters['detour_minimum'] = Field('detour_minimum', 'decimal', True).parse(options['detour_minimum'])
    if 'detour_maximum' in options:
        filters['detour_maximum'] = Field('detour_maximum', 'decimal', True).parse(options['detour_maximum'])
    if 'detour_minimum' in filters and 'detour_maximum' in filters:
        if filters['detour_minimum'] > filters['detour_maximum']:
            raise ValueError('detour:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'route',
        'segment',
        'start_km_minimum',
        'start_km_maximum',
        'stop_km_minimum',
        'stop_km_maximum',
        'toll',
        'detour_minimum',
        'detour_maximum',
    })
    query = normalize_route_corridor_filters(options)
    matching = [record for record in rows if live(record, at) and route_corridor_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
