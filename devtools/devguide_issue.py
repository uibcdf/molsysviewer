"""Compare the local queues with the internal Forgejo board.

    python devtools/devguide_issue.py sync --check
    python devtools/devguide_issue.py sync

The tool only edits derived state labels and never reads state back into a document.
Use the operator credential configured by MolI-git. Keep the public GitHub
records as historical references and translate them through ISSUE_TRACKING.md.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from http.client import HTTPException, HTTPSConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEVGUIDE = ROOT / "devguide"
QUEUES = ("pending_bugs", "pending_bugs/post_1.0", "pending_proposals", "pending_proposals/post_1.0")
STATE_LABELS = {"in-progress", "blocked", "partial"}
LABEL_FOR_STATUS = {"active": "in-progress", "blocked": "blocked", "partial": "partial"}
REPOSITORY = "MolI/molsysviewer"
_MAPPING = re.compile(
    r"^\| \[#(\d+)\]\(https://github\.com/uibcdf/molsysviewer/issues/\1\) "
    r"\| \[#(\d+)\]\(https://git\.uibcdf\.org/MolI/molsysviewer/issues/\2\) \|",
    re.MULTILINE,
)


def _mapping() -> dict[int, int]:
    result = {}
    destinations = set()
    for source, destination in _MAPPING.findall((DEVGUIDE / "ISSUE_TRACKING.md").read_text(encoding="utf-8")):
        if int(source) in result or int(destination) in destinations:
            raise SystemExit(f"Ambiguous issue translation for GitHub #{source} or Forgejo #{destination}")
        result[int(source)] = int(destination)
        destinations.add(int(destination))
    return result


def _api(route: str, method: str = "GET", payload: dict | None = None):
    """Use one fixed HTTPS endpoint. Never forward credentials to a redirect."""
    connection = HTTPSConnection("git.uibcdf.org", timeout=30)
    try:
        token = (Path.home() / ".config/moli-git/forgejo-token").read_text(encoding="utf-8").strip()
        if not token:
            raise SystemExit("Configure the Forgejo token with MolI-git.")
        connection.request(
            method,
            f"/api/v1/repos/{REPOSITORY}/{route}",
            body=json.dumps(payload) if payload is not None else None,
            headers={"Authorization": f"token {token}", "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise SystemExit(f"Forgejo {method} {route} returned HTTP {response.status}")
        raw = response.read()
        return json.loads(raw) if raw else None, response.getheader("X-Total-Count")
    except (OSError, HTTPException, ValueError) as error:
        raise SystemExit(
            f"Forgejo {method} {route} failed ({type(error).__name__}). Check network and MolI-git setup."
        ) from error
    finally:
        connection.close()


def _inventory(route: str, key: str) -> dict[int, dict]:
    """Require a stable advertised total even when the server caps page sizes."""
    found = {}
    total = None
    page = 1
    separator = "&" if "?" in route else "?"
    while True:
        batch, count = _api(f"{route}{separator}limit=50&page={page}")
        if not isinstance(batch, list) or not count or not count.isdecimal():
            raise SystemExit(f"Forgejo {route} returned an incomplete inventory")
        if total is None:
            total = int(count)
        if total != int(count) or len(found) + len(batch) > total or (not batch and len(found) < total):
            raise SystemExit(f"Forgejo {route} changed or ended before the advertised total")
        for item in batch:
            number = item.get(key) if isinstance(item, dict) else None
            if type(number) is not int or number <= 0 or number in found:
                raise SystemExit(f"Forgejo {route} has an invalid or duplicate {key}")
            found[number] = item
        if len(found) == total:
            return found
        page += 1


def _front_matter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise SystemExit(f"{path.relative_to(ROOT)} has no front matter")
    block = text.split("---\n", 2)[1]
    fields: dict[str, str] = {}
    for line in block.splitlines():
        if ":" in line and not line.startswith((" ", "#")):
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
    return fields


def _documents() -> list[tuple[Path, dict[str, str]]]:
    found = []
    for queue in QUEUES:
        directory = DEVGUIDE / queue
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.md")):
            if path.name != "README.md":
                found.append((path, _front_matter(path)))
    return found


def _board() -> dict[int, dict]:
    return {
        number: item
        for number, item in _inventory("issues?state=all&type=issues", "number").items()
        if item.get("pull_request") is None
    }


def _apply(changes):
    labels = _inventory("labels", "id")
    ids = {label["name"]: key for key, label in labels.items() if label["name"] in STATE_LABELS}
    if set(ids) != STATE_LABELS:
        raise SystemExit("Missing Forgejo state labels. No labels changed.")
    for number, add, remove in changes:
        route = f"issues/{number}/labels"
        # Add and remove just the named labels. Leave all other labels intact.
        if add:
            _api(route, "POST", {"labels": [ids[name] for name in sorted(add)]})
        for name in sorted(remove):
            _api(f"{route}/{ids[name]}", "DELETE")
        print(f"  #{number}: +{sorted(add)} -{sorted(remove)}")


def sync(check: bool) -> int:
    documents = _documents()
    board = _board()
    mapping = _mapping()
    changes = []
    errors = []
    seen = set()
    for path, fields in documents:
        name = path.relative_to(DEVGUIDE)
        reference = fields.get("issue", "")
        repository, _, raw = reference.partition("#")
        number = int(raw) if raw.isdecimal() else None
        if repository == "uibcdf/molsysviewer":
            number = mapping.get(number)
        elif repository != REPOSITORY:
            number = None
        if not number:
            errors.append(f"{name}: no unambiguous Forgejo issue for {reference!r}")
            continue
        if number in seen:
            errors.append(f"{name}: repeated Forgejo issue #{number}")
            continue
        seen.add(number)
        issue = board.get(number)
        if issue is None:
            errors.append(f"{name}: {REPOSITORY}#{number} is not on the board")
            continue
        status = fields.get("status")
        if issue.get("state") != "open" or status not in {"open", *LABEL_FOR_STATUS}:
            errors.append(f"{name}: review {status!r} against Forgejo #{number} ({issue.get('state')})")
            continue
        actual = {label["name"] for label in issue["labels"]} & STATE_LABELS
        expected = {LABEL_FOR_STATUS[status]} if status in LABEL_FOR_STATUS else set()
        if expected != actual:
            print(f"  {name}: #{number} expects {sorted(expected)}, found {sorted(actual)}")
            changes.append((number, expected - actual, actual - expected))

    if errors:
        print(*errors, sep="\n", file=sys.stderr)
        return 1
    if changes:
        if check:
            print(f"Forgejo issues with state label discrepancies: {len(changes)}", file=sys.stderr)
            return 1
        _apply(changes)
        return sync(check=True)
    print(f"{len(documents)} documents agree with {len(board)} Forgejo issues checked")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    synchronise = subparsers.add_parser("sync", help="compare the board with the front matter")
    synchronise.add_argument(
        "--check", action="store_true", help="report drift and exit non-zero without changing anything"
    )
    arguments = parser.parse_args()

    if arguments.command == "sync":
        return sync(arguments.check)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
