from copy import deepcopy

import pytest

from swapdock.relay import plan_route
from swapdock.runtime import Missing, Registry
from swapdock.workflow import CHANNELS

AT = '2026-12-01T08:00:00Z'

# 48 km delivery: vehicle at route km 12 with 6 km left, destination at km 60.
# dock-e is the nearest cabinet after the first hop but its pack cannot bridge
# the next gap; dock-b connects only via a 3.5 km detour.
ENTRIES = [
    ('dock-a', 'alpha', 15, 3.5, 100),
    ('dock-e', 'echo', 20, 8.5, 65),
    ('dock-b', 'bravo', 31, 22.5, 100),
    ('dock-d', 'delta', 44, 32.5, 100),
]
REQUEST = {'order': 'order-48', 'trip_km': 48, 'pack_range_km': 20, 'mileage': 12, 'range_km': 6}


def context(entries):
    return {
        'route_corridor': {'segment_km': {segment: position for _, segment, position, _, _ in entries}},
        'dock_nearby': {'dock_segment': {dock: segment for dock, segment, _, _, _ in entries}},
        'battery_profiles': {'charge': {dock: charge for dock, _, _, _, charge in entries}},
        'swap_detour': {'pool': [{'dock': dock, 'entrance': f'{dock} 入口', 'km': km, 'charged_packs': 1}
                                 for dock, _, _, km, _ in entries]},
    }


def test_complete_chain_skips_the_stranding_nearest_cabinet():
    plan = plan_route(context(ENTRIES), dict(REQUEST))
    assert plan['status'] == 'complete'
    assert [segment['dock'] for segment in plan['segments']] == ['dock-a', 'dock-b', 'dock-d']
    assert 'dock-e' not in {segment['dock'] for segment in plan['segments']}
    assert [segment['range_after_km'] for segment in plan['segments']] == [20, 20, 20]
    assert plan['detour_km'] == 4.5
    assert plan['swaps'] == 3
    assert plan['arrival'] == {'ride_km': 16, 'range_left_km': 4}


def test_missing_link_means_the_whole_plan_is_not_complete():
    plan = plan_route(context(ENTRIES[:3]), dict(REQUEST))
    assert plan['status'] == 'incomplete'
    assert [segment['dock'] for segment in plan['segments']] == ['dock-a', 'dock-b']
    assert plan['gap'] == {'stalled_km': 51, 'destination_km': 60, 'short_by_km': 9}


def test_nearest_cabinet_alone_would_stall_before_the_next_one():
    entries = [ENTRIES[0], ENTRIES[1]]
    plan = plan_route(context(entries), dict(REQUEST))
    assert plan['status'] == 'incomplete'
    assert [segment['dock'] for segment in plan['segments']] == ['dock-a']
    assert plan['gap']['stalled_km'] == 35


def test_no_swap_needed_when_current_range_covers_the_trip():
    plan = plan_route(context(ENTRIES), dict(REQUEST, range_km=50))
    assert plan['status'] == 'complete'
    assert plan['segments'] == []
    assert plan['swaps'] == 0
    assert plan['arrival'] == {'ride_km': 48, 'range_left_km': 2}


def test_plan_requires_an_order_for_idempotent_storage():
    with pytest.raises(ValueError, match='order'):
        plan_route(context(ENTRIES), {key: value for key, value in REQUEST.items() if key != 'order'})


FIXTURE = {
    'effective': '2026-12-01T00:00:00Z',
    'channels': {
        'route_corridor': [
            {'id': 'seg-a', 'route': 'relay-line', 'segment': 'alpha', 'start_km': 15, 'stop_km': 18, 'toll': False, 'detour': 0.2},
            {'id': 'seg-e', 'route': 'relay-line', 'segment': 'echo', 'start_km': 20, 'stop_km': 24, 'toll': False, 'detour': 0.2},
            {'id': 'seg-b', 'route': 'relay-line', 'segment': 'bravo', 'start_km': 31, 'stop_km': 35, 'toll': False, 'detour': 3.0},
            {'id': 'seg-d', 'route': 'relay-line', 'segment': 'delta', 'start_km': 44, 'stop_km': 48, 'toll': False, 'detour': 0.2},
        ],
        'dock_nearby': [
            {'id': 'near-a', 'dock': 'dock-a', 'segment': 'alpha', 'spur': 0.2, 'stock': 2, 'verified': True},
            {'id': 'near-e', 'dock': 'dock-e', 'segment': 'echo', 'spur': 0.2, 'stock': 1, 'verified': True},
            {'id': 'near-b', 'dock': 'dock-b', 'segment': 'bravo', 'spur': 0.4, 'stock': 1, 'verified': True},
            {'id': 'near-d', 'dock': 'dock-d', 'segment': 'delta', 'spur': 0.2, 'stock': 3, 'verified': True},
        ],
        'partner_network': [
            {'id': 'partner-a', 'dock': 'dock-a', 'network': 'cargo-club', 'segment': 'alpha', 'offset': 0.2, 'rating': 5, 'contract': True},
            {'id': 'partner-e', 'dock': 'dock-e', 'network': 'cargo-club', 'segment': 'echo', 'offset': 0.2, 'rating': 5, 'contract': True},
            {'id': 'partner-b', 'dock': 'dock-b', 'network': 'cargo-club', 'segment': 'bravo', 'offset': 0.4, 'rating': 5, 'contract': True},
            {'id': 'partner-d', 'dock': 'dock-d', 'network': 'cargo-club', 'segment': 'delta', 'offset': 0.2, 'rating': 5, 'contract': True},
        ],
        'battery_profiles': [
            {'id': 'pack-a', 'dock': 'dock-a', 'family': 'gen4', 'slots': 2, 'charge': 100, 'voltage': 48},
            {'id': 'pack-e', 'dock': 'dock-e', 'family': 'gen4', 'slots': 1, 'charge': 65, 'voltage': 48},
            {'id': 'pack-b', 'dock': 'dock-b', 'family': 'gen4', 'slots': 1, 'charge': 100, 'voltage': 48},
            {'id': 'pack-d', 'dock': 'dock-d', 'family': 'gen4', 'slots': 3, 'charge': 100, 'voltage': 48},
        ],
        'cabinet_shutdowns': [
            {'id': 'state-a', 'dock': 'dock-a', 'operating': True, 'checked': '2026-12-01T07:50:00Z'},
            {'id': 'state-e', 'dock': 'dock-e', 'operating': True, 'checked': '2026-12-01T07:50:00Z'},
            {'id': 'state-b', 'dock': 'dock-b', 'operating': True, 'checked': '2026-12-01T07:50:00Z'},
            {'id': 'state-d', 'dock': 'dock-d', 'operating': True, 'checked': '2026-12-01T07:50:00Z'},
        ],
        'swap_detour': [
            {'id': 'guide-a', 'dock': 'dock-a', 'entrance': '甲库东门', 'enabled': True, 'entrance_km': 0.1},
            {'id': 'guide-e', 'dock': 'dock-e', 'entrance': '乙库北门', 'enabled': True, 'entrance_km': 0.1},
            {'id': 'guide-b', 'dock': 'dock-b', 'entrance': '丙库停车场', 'enabled': True, 'entrance_km': 0.1},
            {'id': 'guide-d', 'dock': 'dock-d', 'entrance': '丁库南门', 'enabled': True, 'entrance_km': 0.1},
        ],
    },
}
TRIP_REQUEST = {'route': 'relay-line', 'mileage': 12, 'battery': 'gen4', 'range_km': 6,
                'partner': 'cargo-club', 'order': 'order-48', 'trip_km': 48, 'pack_range_km': 20,
                'at': AT}


def relay_store(tmp_path):
    store = Registry(tmp_path / 'relay.sqlite', CHANNELS)
    store.provision(deepcopy(FIXTURE))
    return store


def stored_plans(store):
    with store.connect() as connection:
        return connection.execute('SELECT order_id, payload FROM plans').fetchall()


def test_find_swap_with_destination_returns_the_full_relay(tmp_path):
    store = relay_store(tmp_path)
    decision = store.decide(dict(TRIP_REQUEST))
    relay = decision['relay']
    assert relay['status'] == 'complete'
    assert relay['issued'] == 'issued'
    assert [segment['dock'] for segment in relay['segments']] == ['dock-a', 'dock-b', 'dock-d']
    assert {entry['dock'] for entry in decision['result']['pool']} == {'dock-a', 'dock-e', 'dock-b', 'dock-d'}
    assert store.plan_status('order-48')['status'] == 'valid'


def test_same_order_rerun_reuses_the_plan_without_appending_cabinets(tmp_path):
    store = relay_store(tmp_path)
    first = store.decide(dict(TRIP_REQUEST))['relay']
    second = store.decide(dict(TRIP_REQUEST))['relay']
    assert second['issued'] == 'reused'
    assert second['segments'] == first['segments']
    assert second['fingerprint'] == first['fingerprint']
    rows = stored_plans(store)
    assert len(rows) == 1
    assert rows[0]['payload'].count('dock-a') == 1


def test_plain_find_swap_keeps_the_current_range_window_and_has_no_relay(tmp_path):
    store = relay_store(tmp_path)
    plain = {key: value for key, value in TRIP_REQUEST.items()
             if key not in ('order', 'trip_km', 'pack_range_km')}
    decision = store.decide(plain)
    assert 'relay' not in decision
    assert decision['result']['items'] == ['dock-a']
    assert stored_plans(store) == []


def test_upstream_update_invalidates_then_replaces_the_issued_plan(tmp_path):
    store = relay_store(tmp_path)
    issued = store.decide(dict(TRIP_REQUEST))['relay']
    assert store.plan_status('order-48')['status'] == 'valid'
    store.publish('battery_profiles', {
        'revision': 'pack-b-drain', 'effective': '2026-12-01T08:01:00Z',
        'expected': 'baseline', 'mode': 'delta',
        'rows': [{'id': 'pack-b', 'dock': 'dock-b', 'family': 'gen4', 'slots': 1, 'charge': 60, 'voltage': 48}],
    })
    assert store.plan_status('order-48')['status'] == 'invalidated'
    rerun = store.decide(dict(TRIP_REQUEST, at='2026-12-01T08:01:00Z'))['relay']
    assert rerun['issued'] == 'replaced'
    assert rerun['superseded'] == issued['fingerprint']
    assert rerun['status'] == 'incomplete'
    assert [segment['dock'] for segment in rerun['segments']] == ['dock-a']
    assert rerun['gap']['short_by_km'] == 25
    assert store.plan_status('order-48')['status'] == 'valid'
    assert len(stored_plans(store)) == 1


def test_unknown_order_has_no_plan(tmp_path):
    store = relay_store(tmp_path)
    with pytest.raises(Missing):
        store.plan_status('nobody')
