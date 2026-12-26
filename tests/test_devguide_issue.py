"""Receive complete Forgejo inventories and translate historical issue references."""

import json
from pathlib import Path

import pytest
from devtools import devguide_issue as tracker

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "devguide/pending_proposals/native_copy_contract_receiving.md"


def test_board_keeps_older_issues_across_native_pages(monkeypatch):
    fixture = json.loads((ROOT / "tests/fixtures/devguide_board_pages.json").read_text(encoding="utf-8"))
    assert sum(fixture["native_page_sizes"]) > 200
    pages = fixture["pages"]
    seen = []

    def replay(route):
        seen.append(route)
        return pages[len(seen) - 1], str(sum(map(len, pages)))

    monkeypatch.setattr(tracker, "_api", replay)
    board = tracker._board()
    assert seen == [f"issues?state=all&type=issues&limit=50&page={i}" for i in (1, 2, 3)]
    assert board[35]["state"] == "open"
    assert board[256]["state"] == "closed"
    assert {label["name"] for label in board[259]["labels"]} >= {"blocked", "proposal"}
    assert fixture["pull_request_number"] not in board


@pytest.mark.parametrize("last", [([], "2"), ([{"number": 1}], "2"), ([], "1"), ([], None)])
def test_partial_or_repeated_inventory_aborts_before_edits(monkeypatch, last):
    responses = iter([([{"number": 1}], "2"), last])
    monkeypatch.setattr(tracker, "_api", lambda route: next(responses))
    with pytest.raises(SystemExit, match="inventory|total|duplicate"):
        tracker.sync(check=False)


def test_empty_board_is_not_a_fabricated_successful_inventory(monkeypatch, capsys):
    monkeypatch.setattr(tracker, "_api", lambda route: ([], "0"))
    fields = {"issue": "MolI/molsysviewer#259", "status": "blocked"}
    monkeypatch.setattr(tracker, "_documents", lambda: [(REPORT, fields)])
    assert tracker.sync(check=True) == 1
    assert "#259 is not on the board" in capsys.readouterr().err


def test_check_distinguishes_same_number_and_recovered_reference(monkeypatch):
    references = tracker._mapping()
    assert references[294] == 357 and references[400] == 347
    docs = [
        (REPORT, {"issue": "uibcdf/molsysviewer#294", "status": "partial"}),
        (REPORT, {"issue": "MolI/molsysviewer#294", "status": "active"}),
    ]
    monkeypatch.setattr(tracker, "_documents", lambda: docs)
    board = {
        294: {"state": "open", "labels": [{"name": "in-progress"}]},
        357: {"state": "open", "labels": [{"name": "partial"}]},
    }
    monkeypatch.setattr(tracker, "_board", lambda: board)
    monkeypatch.setattr(tracker, "_api", lambda *a: pytest.fail("unexpected write"))
    assert tracker.sync(check=True) == 0
    board[294]["labels"] = []
    assert tracker.sync(check=True) == 1
    docs.append((REPORT, {"issue": "uibcdf/molsysviewer#888888", "status": "open"}))
    assert tracker.sync(check=False) == 1
    docs[-1][1]["issue"] = "MolI/molsysviewer#357"
    assert tracker.sync(check=False) == 1


def test_apply_only_changes_derived_labels_on_translated_issue_then_checks_again(monkeypatch):
    monkeypatch.setattr(
        tracker, "_documents", lambda: [(REPORT, {"issue": "uibcdf/molsysviewer#400", "status": "active"})]
    )
    board = {347: {"state": "open", "labels": [{"name": "partial"}, {"name": "bug"}]}}
    monkeypatch.setattr(tracker, "_board", lambda: board)
    changes = []

    def replay(route, method="GET", payload=None):
        if method == "GET":
            assert route == "labels?limit=50&page=1"
            return [
                {"name": "partial", "id": 27},
                {"name": "in-progress", "id": 23},
                {"name": "blocked", "id": 19},
            ], "3"
        changes.append((method, route, payload))
        if method == "DELETE":
            board[347]["labels"] = [{"name": "bug"}, {"name": "in-progress"}]

    monkeypatch.setattr(tracker, "_api", replay)
    assert tracker.sync(check=False) == 0
    assert changes == [("POST", "issues/347/labels", {"labels": [23]}), ("DELETE", "issues/347/labels/27", None)]
