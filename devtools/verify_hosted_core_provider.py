"""Select and identify the exact staged MolSysMT archive for core browser CI."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import json
import os
import platform
import re
import sys
import sysconfig
from contextlib import redirect_stdout
from pathlib import Path

from release_evidence import check_hosted_provider, require


def staged_spec(version: str, filename: str, digest: str) -> str:
    part = r"(?:0|[1-9][0-9]*)"
    require(bool(re.fullmatch(rf"{part}\.{part}\.{part}", version)), "Invalid MolSysMT version")
    match = re.fullmatch(rf"molsysmt-{re.escape(version)}-(pyabi3[a-zA-Z0-9]+_[0-9]+)\.(?:conda|tar\.bz2)", filename)
    require(match is not None, "Expected an exact MolSysMT Linux ABI3 archive for the requested version")
    require(bool(re.fullmatch(r"[0-9a-f]{64}", digest)), "Expected the staged MolSysMT SHA-256")
    return f"molsysmt={version}={match.group(1)}"


def installed_record(prefix: Path) -> dict:
    records = [json.loads(path.read_text(encoding="utf-8")) for path in (prefix / "conda-meta").glob("molsysmt-*.json")]
    require(len(records) == 1, "Expected one installed MolSysMT Conda record")
    return {key: records[0].get(key) for key in ("name", "version", "subdir", "channel", "url", "fn", "sha256")}


def imported_files(version: str) -> dict:
    require(importlib.metadata.version("molsysmt") == version, "Imported MolSysMT distribution version differs")
    site = Path(sysconfig.get_path("platlib")).resolve()
    result = {}
    for name in ("molsysmt", "molsysmt._rust"):
        origin = Path(importlib.import_module(name).__file__).resolve()
        require(origin.is_relative_to(site / "molsysmt"), f"{name} resolved outside the Conda environment")
        with origin.open("rb") as stream:
            result[origin.relative_to(site).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("spec", "record"))
    args = parser.parse_args()
    version = os.environ["MOLSYSMT_VERSION"]
    filename = os.environ["MOLSYSMT_FILENAME"]
    digest = os.environ["MOLSYSMT_SHA256"]
    spec = staged_spec(version, filename, digest)
    if args.operation == "spec":
        print(spec)
        return

    require(sys.platform == "linux" and platform.machine() == "x86_64", "Hosted core provider requires Linux x86-64")
    run = {
        "id": int(os.environ["GITHUB_RUN_ID"]),
        "run_attempt": int(os.environ["GITHUB_RUN_ATTEMPT"]),
        "head_sha": os.environ["GITHUB_SHA"],
    }
    receipt = {
        "schema": "molsysviewer.hosted-core-provider@1",
        "run_id": run["id"],
        "run_attempt": run["run_attempt"],
        "candidate_sha": run["head_sha"],
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "package": installed_record(Path(sys.prefix)),
    }
    check_hosted_provider(receipt, run, version, {"subdir": "linux-64", "filename": filename, "sha256": digest})
    with redirect_stdout(sys.stderr):
        receipt["imports"] = imported_files(version)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
