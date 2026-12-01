from collections.abc import Mapping
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from .runtime import Registry
from .route_corridor import service as route_corridor
from .dock_nearby import service as dock_nearby
from .partner_network import service as partner_network
from .battery_profiles import service as battery_profiles
from .cabinet_shutdowns import service as cabinet_shutdowns
from .swap_detour import service as swap_detour

TITLE = '货运电单车换电柜召回'
CHANNELS = {
    'route_corridor': route_corridor,
    'dock_nearby': dock_nearby,
    'partner_network': partner_network,
    'battery_profiles': battery_profiles,
    'cabinet_shutdowns': cabinet_shutdowns,
    'swap_detour': swap_detour,
}
SAMPLE = Path(__file__).resolve().parents[2] / 'sample_data' / 'operations.json'


def fixture():
    source = Path(os.environ.get('SERVICE_FIXTURE', SAMPLE))
    return json.loads(source.read_text(encoding='utf-8'))


def open_store(path=None):
    target = path or os.environ.get('SERVICE_DB', 'var/state.sqlite3')
    store = Registry(target, CHANNELS)
    store.provision(fixture())
    return store


def summarize(result):
    if result['status'] != 'served':
        return result
    summary = {'receipt': result.get('receipt'), 'result': result['result'],
               'versions': {stage['channel']: stage['revision'] for stage in result['trace']},
               'quarantined': {stage['channel']: stage['quarantined'] for stage in result['trace'] if stage['quarantined']}}
    if 'relay' in result:
        summary['relay'] = result['relay']
    return summary


def demonstration():
    sample = fixture()
    with TemporaryDirectory(prefix='service-demo-') as directory:
        database = Path(directory) / 'decisions.sqlite'
        store = open_store(database)
        change = sample['change']
        channel = change['channel']
        baseline = store.decide(sample['request'])
        update = store.publish(channel, change['publication'])
        changed = open_store(database).decide(dict(sample['request'], at=change['after']))
        reversal = store.rollback(channel, change['rollback'])
        restored = open_store(database).decide(dict(sample['request'], at=change['restored']))
        dirty_request = sample['degraded']
        if not isinstance(dirty_request, Mapping):
            raise ValueError('degraded fixture must be a request object')
        degraded = store.decide(dirty_request)
        report = {'service': TITLE, 'baseline': summarize(baseline), 'publication': update,
                  'changed': summarize(changed), 'rollback': reversal,
                  'restored': summarize(restored), 'degraded': summarize(degraded)}
        trip = sample.get('trip')
        if isinstance(trip, Mapping):
            report['trip'] = {'baseline': summarize(store.decide(trip)),
                              'changed': summarize(open_store(database).decide(dict(trip, at=change['after']))),
                              'restored': summarize(open_store(database).decide(dict(trip, at=change['restored'])))}
        return report
