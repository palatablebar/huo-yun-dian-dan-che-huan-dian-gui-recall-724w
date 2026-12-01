from copy import deepcopy

from swapdock.swap_detour.service import inspect, materialize, run
from swapdock.runtime import instant


ROWS = [{'id': 'pier-guide', 'dock': 'pier-lane', 'entrance': '轮渡北门内侧', 'enabled': True, 'entrance_km': 0.1},
 {'id': 'market-guide',
  'dock': 'fishmarket',
  'entrance': '鱼市东门停车棚',
  'enabled': True,
  'entrance_km': 0.2}]
UPSTREAM = {'cabinet_shutdowns': {'items': ['pier-lane', 'fishmarket'],
                       'reasons': {'ring': 'outside_toll_permission', 'west': 'already_passed'},
                       'distance': {'fishmarket': 2.9, 'pier-lane': 1.8},
                       'stock': {'pier-lane': 2, 'fishmarket': 1}}}
QUERY = {'route': 'river-east',
 'mileage': 12,
 'battery': 'gen4',
 'range_km': 6,
 'partner': 'cargo-club',
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['pier-lane', 'fishmarket']}


def test_current_swap_detour_decision_matches_reference():
    receipt = inspect(deepcopy(ROWS), QUERY, UPSTREAM, AT)
    assert receipt['evaluated'] == len(ROWS)
    assert receipt['rejected'] == []
    for key, value in EXPECTED.items():
        assert receipt['decision'][key] == value


def test_duplicate_identifiers_leave_previous_revision_intact():
    accepted, rejected = materialize(ROWS, [ROWS[0], dict(ROWS[0], operation='remove')], allow_remove=True)
    assert sorted(row['id'] for row in accepted) == sorted(row['id'] for row in ROWS)
    assert [item['reason'] for item in rejected] == ['ambiguous_identifier', 'ambiguous_identifier']


def test_invalid_supplier_value_is_quarantined_at_its_row():
    accepted, rejected = materialize([], [dict(ROWS[0], dock=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('dock:')


def test_temporal_window_is_half_open():
    effective, _ = materialize([], [dict(row, ends=QUERY['at']) for row in ROWS], allow_remove=False)
    assert len(effective) == len(ROWS)
    assert run(effective, QUERY, UPSTREAM, AT) == run([], QUERY, UPSTREAM, AT)


def test_delta_withdrawal_removes_only_its_object():
    baseline, _ = materialize([], ROWS, allow_remove=False)
    removed = ROWS[0]['id']
    accepted, rejected = materialize(baseline, [{'id': removed, 'operation': 'remove'}], allow_remove=True)
    assert [row['id'] for row in accepted] == sorted(row['id'] for row in baseline if row['id'] != removed)
    unchanged, duplicate = materialize(accepted, [{'id': removed, 'operation': 'remove'}], allow_remove=True)
    assert rejected == []
    assert duplicate[0]['reason'] == 'unknown_withdrawal'
    assert unchanged == accepted


def test_extra_indoor_distance_participates_in_range_check():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    rows[1]["entrance_km"] = 9
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["items"] == ["pier-lane"]
    assert decision["reasons"]["fishmarket"] == "walk_up_outside_range"
