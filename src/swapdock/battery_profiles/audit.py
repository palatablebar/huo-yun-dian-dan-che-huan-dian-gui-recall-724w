from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def battery_profiles_distribution(records):
    snapshot = {}
    dock_samples = (item['dock'] for item in records)
    snapshot['dock'] = categories(dock_samples)
    family_samples = (item['family'] for item in records)
    snapshot['family'] = categories(family_samples)
    slots_samples = (item['slots'] for item in records)
    snapshot['slots'] = magnitudes(slots_samples)
    charge_samples = (item['charge'] for item in records)
    snapshot['charge'] = magnitudes(charge_samples)
    voltage_samples = (item['voltage'] for item in records)
    snapshot['voltage'] = magnitudes(voltage_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=battery_profiles_distribution)
    impact["prior_warnings"] = battery_profiles_warnings(previous)
    impact["current_warnings"] = battery_profiles_warnings(proposed)
    return impact


def battery_profiles_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if not 0 <= entry['charge'] <= 100:
            signals.append('battery_charge_not_percentage')
        if not 12 <= entry['voltage'] <= 100:
            signals.append('incompatible_supply_voltage')
        if entry['slots'] < 0:
            signals.append('allocated_packs_below_zero')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def battery_profiles_filters(record, query):
    if 'dock' in query and record.get('dock') != query['dock']:
        return False
    if 'family' in query and record.get('family') != query['family']:
        return False
    if 'slots_minimum' in query:
        threshold = query['slots_minimum']
        if 'slots' not in record or record['slots'] < threshold:
            return False
    if 'slots_maximum' in query:
        threshold = query['slots_maximum']
        if 'slots' not in record or record['slots'] > threshold:
            return False
    if 'charge_minimum' in query:
        threshold = query['charge_minimum']
        if 'charge' not in record or record['charge'] < threshold:
            return False
    if 'charge_maximum' in query:
        threshold = query['charge_maximum']
        if 'charge' not in record or record['charge'] > threshold:
            return False
    if 'voltage_minimum' in query:
        threshold = query['voltage_minimum']
        if 'voltage' not in record or record['voltage'] < threshold:
            return False
    if 'voltage_maximum' in query:
        threshold = query['voltage_maximum']
        if 'voltage' not in record or record['voltage'] > threshold:
            return False
    return True


def normalize_battery_profiles_filters(options):
    filters = {}
    if 'dock' in options:
        filters['dock'] = Field('dock', 'text', True).parse(options['dock'])
    if 'family' in options:
        filters['family'] = Field('family', 'text', True).parse(options['family'])
    if 'slots_minimum' in options:
        filters['slots_minimum'] = Field('slots_minimum', 'integer', True).parse(options['slots_minimum'])
    if 'slots_maximum' in options:
        filters['slots_maximum'] = Field('slots_maximum', 'integer', True).parse(options['slots_maximum'])
    if 'slots_minimum' in filters and 'slots_maximum' in filters:
        if filters['slots_minimum'] > filters['slots_maximum']:
            raise ValueError('slots:invalid_range')
    if 'charge_minimum' in options:
        filters['charge_minimum'] = Field('charge_minimum', 'integer', True).parse(options['charge_minimum'])
    if 'charge_maximum' in options:
        filters['charge_maximum'] = Field('charge_maximum', 'integer', True).parse(options['charge_maximum'])
    if 'charge_minimum' in filters and 'charge_maximum' in filters:
        if filters['charge_minimum'] > filters['charge_maximum']:
            raise ValueError('charge:invalid_range')
    if 'voltage_minimum' in options:
        filters['voltage_minimum'] = Field('voltage_minimum', 'integer', True).parse(options['voltage_minimum'])
    if 'voltage_maximum' in options:
        filters['voltage_maximum'] = Field('voltage_maximum', 'integer', True).parse(options['voltage_maximum'])
    if 'voltage_minimum' in filters and 'voltage_maximum' in filters:
        if filters['voltage_minimum'] > filters['voltage_maximum']:
            raise ValueError('voltage:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'dock',
        'family',
        'slots_minimum',
        'slots_maximum',
        'charge_minimum',
        'charge_maximum',
        'voltage_minimum',
        'voltage_maximum',
    })
    query = normalize_battery_profiles_filters(options)
    matching = [record for record in rows if live(record, at) and battery_profiles_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
