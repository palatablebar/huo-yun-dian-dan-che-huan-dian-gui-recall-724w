from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def cabinet_shutdowns_distribution(records):
    snapshot = {}
    dock_samples = (item['dock'] for item in records)
    snapshot['dock'] = categories(dock_samples)
    operating_samples = (item['operating'] for item in records)
    snapshot['operating'] = toggles(operating_samples)
    checked_samples = (item['checked'] for item in records)
    snapshot['checked'] = magnitudes(checked_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=cabinet_shutdowns_distribution)
    impact["prior_warnings"] = cabinet_shutdowns_warnings(previous)
    impact["current_warnings"] = cabinet_shutdowns_warnings(proposed)
    return impact


def cabinet_shutdowns_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if 'ends' in entry and entry['checked'] >= entry['ends']:
            signals.append('monitor_report_after_expiry')
        if not entry['operating'] and entry['dock'] == '*':
            signals.append('blocking_report_for_every_terminal')
        if any(character.isspace() for character in entry['dock']):
            signals.append('terminal_id_with_space')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def cabinet_shutdowns_filters(record, query):
    if 'dock' in query and record.get('dock') != query['dock']:
        return False
    if 'operating' in query and record.get('operating') != query['operating']:
        return False
    if 'checked_minimum' in query:
        threshold = query['checked_minimum']
        if 'checked' not in record or record['checked'] < threshold:
            return False
    if 'checked_maximum' in query:
        threshold = query['checked_maximum']
        if 'checked' not in record or record['checked'] > threshold:
            return False
    return True


def normalize_cabinet_shutdowns_filters(options):
    filters = {}
    if 'dock' in options:
        filters['dock'] = Field('dock', 'text', True).parse(options['dock'])
    if 'operating' in options:
        filters['operating'] = Field('operating', 'flag', True).parse(options['operating'])
    if 'checked_minimum' in options:
        filters['checked_minimum'] = Field('checked_minimum', 'instant', True).parse(options['checked_minimum'])
    if 'checked_maximum' in options:
        filters['checked_maximum'] = Field('checked_maximum', 'instant', True).parse(options['checked_maximum'])
    if 'checked_minimum' in filters and 'checked_maximum' in filters:
        if filters['checked_minimum'] > filters['checked_maximum']:
            raise ValueError('checked:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'dock',
        'operating',
        'checked_minimum',
        'checked_maximum',
    })
    query = normalize_cabinet_shutdowns_filters(options)
    matching = [record for record in rows if live(record, at) and cabinet_shutdowns_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
