from copy import deepcopy

from swapdock.dock_nearby.service import inspect, materialize, run
from swapdock.runtime import instant


ROWS = [{'id': 'quay-entry', 'dock': 'pier-lane', 'segment': 'quay', 'spur': 0.8, 'stock': 3, 'verified': True},
 {'id': 'market-entry',
  'dock': 'fishmarket',
  'segment': 'quay',
  'spur': 1.9,
  'stock': 4,
  'verified': True}]
UPSTREAM = {'route_corridor': {'items': ['quay'],
                    'reasons': {'ring': 'outside_toll_permission', 'west': 'already_passed'},
                    'approach': {'quay': 1},
                    'remaining': 6}}
QUERY = {'route': 'river-east',
 'mileage': 12,
 'battery': 'gen4',
 'range_km': 6,
 'partner': 'cargo-club',
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['pier-lane', 'fishmarket']}


def test_current_dock_nearby_decision_matches_reference():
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


def test_same_segment_can_still_be_outside_vehicle_range():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    rows[0]["spur"] = 7
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["items"] == ["fishmarket"]
    assert decision["reasons"]["pier-lane"] == "spur_outside_range"
