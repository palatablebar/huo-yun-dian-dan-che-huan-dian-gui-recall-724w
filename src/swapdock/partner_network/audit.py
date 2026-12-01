from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def partner_network_distribution(records):
    snapshot = {}
    dock_samples = (item['dock'] for item in records)
    snapshot['dock'] = categories(dock_samples)
    network_samples = (item['network'] for item in records)
    snapshot['network'] = categories(network_samples)
    segment_samples = (item['segment'] for item in records)
    snapshot['segment'] = categories(segment_samples)
    offset_samples = (item['offset'] for item in records)
    snapshot['offset'] = magnitudes(offset_samples)
    rating_samples = (item['rating'] for item in records)
    snapshot['rating'] = magnitudes(rating_samples)
    contract_samples = (item['contract'] for item in records)
    snapshot['contract'] = toggles(contract_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=partner_network_distribution)
    impact["prior_warnings"] = partner_network_warnings(previous)
    impact["current_warnings"] = partner_network_warnings(proposed)
    return impact


def partner_network_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['offset'] < 0:
            signals.append('negative_partner_route_offset')
        if entry['contract'] and entry['rating'] <= 0:
            signals.append('verified_partner_has_no_rank_signal')
        if entry['network'] == '*':
            signals.append('unsupported_network_wildcard')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def partner_network_filters(record, query):
    if 'dock' in query and record.get('dock') != query['dock']:
        return False
    if 'network' in query and record.get('network') != query['network']:
        return False
    if 'segment' in query and record.get('segment') != query['segment']:
        return False
    if 'offset_minimum' in query:
        threshold = query['offset_minimum']
        if 'offset' not in record or record['offset'] < threshold:
            return False
    if 'offset_maximum' in query:
        threshold = query['offset_maximum']
        if 'offset' not in record or record['offset'] > threshold:
            return False
    if 'rating_minimum' in query:
        threshold = query['rating_minimum']
        if 'rating' not in record or record['rating'] < threshold:
            return False
    if 'rating_maximum' in query:
        threshold = query['rating_maximum']
        if 'rating' not in record or record['rating'] > threshold:
            return False
    if 'contract' in query and record.get('contract') != query['contract']:
        return False
    return True


def normalize_partner_network_filters(options):
    filters = {}
    if 'dock' in options:
        filters['dock'] = Field('dock', 'text', True).parse(options['dock'])
    if 'network' in options:
        filters['network'] = Field('network', 'text', True).parse(options['network'])
    if 'segment' in options:
        filters['segment'] = Field('segment', 'text', True).parse(options['segment'])
    if 'offset_minimum' in options:
        filters['offset_minimum'] = Field('offset_minimum', 'decimal', True).parse(options['offset_minimum'])
    if 'offset_maximum' in options:
        filters['offset_maximum'] = Field('offset_maximum', 'decimal', True).parse(options['offset_maximum'])
    if 'offset_minimum' in filters and 'offset_maximum' in filters:
        if filters['offset_minimum'] > filters['offset_maximum']:
            raise ValueError('offset:invalid_range')
    if 'rating_minimum' in options:
        filters['rating_minimum'] = Field('rating_minimum', 'integer', True).parse(options['rating_minimum'])
    if 'rating_maximum' in options:
        filters['rating_maximum'] = Field('rating_maximum', 'integer', True).parse(options['rating_maximum'])
    if 'rating_minimum' in filters and 'rating_maximum' in filters:
        if filters['rating_minimum'] > filters['rating_maximum']:
            raise ValueError('rating:invalid_range')
    if 'contract' in options:
        filters['contract'] = Field('contract', 'flag', True).parse(options['contract'])
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'dock',
        'network',
        'segment',
        'offset_minimum',
        'offset_maximum',
        'rating_minimum',
        'rating_maximum',
        'contract',
    })
    query = normalize_partner_network_filters(options)
    matching = [record for record in rows if live(record, at) and partner_network_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
