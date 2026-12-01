from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def swap_detour_distribution(records):
    snapshot = {}
    dock_samples = (item['dock'] for item in records)
    snapshot['dock'] = categories(dock_samples)
    entrance_samples = (item['entrance'] for item in records)
    snapshot['entrance'] = categories(entrance_samples)
    enabled_samples = (item['enabled'] for item in records)
    snapshot['enabled'] = toggles(enabled_samples)
    entrance_km_samples = (item['entrance_km'] for item in records)
    snapshot['entrance_km'] = magnitudes(entrance_km_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=swap_detour_distribution)
    impact["prior_warnings"] = swap_detour_warnings(previous)
    impact["current_warnings"] = swap_detour_warnings(proposed)
    return impact


def swap_detour_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['entrance_km'] < 0:
            signals.append('negative_approach_length')
        if entry['entrance_km'] > 50:
            signals.append('excessive_onsite_drive_length')
        if entry['enabled'] and len(entry['entrance']) < 3:
            signals.append('short_access_instruction_for_active_cabinet')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def swap_detour_filters(record, query):
    if 'dock' in query and record.get('dock') != query['dock']:
        return False
    if 'entrance' in query and record.get('entrance') != query['entrance']:
        return False
    if 'enabled' in query and record.get('enabled') != query['enabled']:
        return False
    if 'entrance_km_minimum' in query:
        threshold = query['entrance_km_minimum']
        if 'entrance_km' not in record or record['entrance_km'] < threshold:
            return False
    if 'entrance_km_maximum' in query:
        threshold = query['entrance_km_maximum']
        if 'entrance_km' not in record or record['entrance_km'] > threshold:
            return False
    return True


def normalize_swap_detour_filters(options):
    filters = {}
    if 'dock' in options:
        filters['dock'] = Field('dock', 'text', True).parse(options['dock'])
    if 'entrance' in options:
        filters['entrance'] = Field('entrance', 'text', True).parse(options['entrance'])
    if 'enabled' in options:
        filters['enabled'] = Field('enabled', 'flag', True).parse(options['enabled'])
    if 'entrance_km_minimum' in options:
        filters['entrance_km_minimum'] = Field('entrance_km_minimum', 'decimal', True).parse(options['entrance_km_minimum'])
    if 'entrance_km_maximum' in options:
        filters['entrance_km_maximum'] = Field('entrance_km_maximum', 'decimal', True).parse(options['entrance_km_maximum'])
    if 'entrance_km_minimum' in filters and 'entrance_km_maximum' in filters:
        if filters['entrance_km_minimum'] > filters['entrance_km_maximum']:
            raise ValueError('entrance_km:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'dock',
        'entrance',
        'enabled',
        'entrance_km_minimum',
        'entrance_km_maximum',
    })
    query = normalize_swap_detour_filters(options)
    matching = [record for record in rows if live(record, at) and swap_detour_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
