from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def dock_nearby_distribution(records):
    snapshot = {}
    dock_samples = (item['dock'] for item in records)
    snapshot['dock'] = categories(dock_samples)
    segment_samples = (item['segment'] for item in records)
    snapshot['segment'] = categories(segment_samples)
    spur_samples = (item['spur'] for item in records)
    snapshot['spur'] = magnitudes(spur_samples)
    stock_samples = (item['stock'] for item in records)
    snapshot['stock'] = magnitudes(stock_samples)
    verified_samples = (item['verified'] for item in records)
    snapshot['verified'] = toggles(verified_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=dock_nearby_distribution)
    impact["prior_warnings"] = dock_nearby_warnings(previous)
    impact["current_warnings"] = dock_nearby_warnings(proposed)
    return impact


def dock_nearby_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if not 0 <= entry['spur'] <= 250:
            signals.append('approach_distance_out_of_service_range')
        if entry['stock'] < 0:
            signals.append('cabinet_stock_below_zero')
        if not entry['verified'] and entry['stock'] > 0:
            signals.append('positive_stock_at_an_unverified_location')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def dock_nearby_filters(record, query):
    if 'dock' in query and record.get('dock') != query['dock']:
        return False
    if 'segment' in query and record.get('segment') != query['segment']:
        return False
    if 'spur_minimum' in query:
        threshold = query['spur_minimum']
        if 'spur' not in record or record['spur'] < threshold:
            return False
    if 'spur_maximum' in query:
        threshold = query['spur_maximum']
        if 'spur' not in record or record['spur'] > threshold:
            return False
    if 'stock_minimum' in query:
        threshold = query['stock_minimum']
        if 'stock' not in record or record['stock'] < threshold:
            return False
    if 'stock_maximum' in query:
        threshold = query['stock_maximum']
        if 'stock' not in record or record['stock'] > threshold:
            return False
    if 'verified' in query and record.get('verified') != query['verified']:
        return False
    return True


def normalize_dock_nearby_filters(options):
    filters = {}
    if 'dock' in options:
        filters['dock'] = Field('dock', 'text', True).parse(options['dock'])
    if 'segment' in options:
        filters['segment'] = Field('segment', 'text', True).parse(options['segment'])
    if 'spur_minimum' in options:
        filters['spur_minimum'] = Field('spur_minimum', 'decimal', True).parse(options['spur_minimum'])
    if 'spur_maximum' in options:
        filters['spur_maximum'] = Field('spur_maximum', 'decimal', True).parse(options['spur_maximum'])
    if 'spur_minimum' in filters and 'spur_maximum' in filters:
        if filters['spur_minimum'] > filters['spur_maximum']:
            raise ValueError('spur:invalid_range')
    if 'stock_minimum' in options:
        filters['stock_minimum'] = Field('stock_minimum', 'integer', True).parse(options['stock_minimum'])
    if 'stock_maximum' in options:
        filters['stock_maximum'] = Field('stock_maximum', 'integer', True).parse(options['stock_maximum'])
    if 'stock_minimum' in filters and 'stock_maximum' in filters:
        if filters['stock_minimum'] > filters['stock_maximum']:
            raise ValueError('stock:invalid_range')
    if 'verified' in options:
        filters['verified'] = Field('verified', 'flag', True).parse(options['verified'])
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'dock',
        'segment',
        'spur_minimum',
        'spur_maximum',
        'stock_minimum',
        'stock_maximum',
        'verified',
    })
    query = normalize_dock_nearby_filters(options)
    matching = [record for record in rows if live(record, at) and dock_nearby_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
