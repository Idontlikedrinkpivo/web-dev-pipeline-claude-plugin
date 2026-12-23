#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The exact versions of the npm, Python and Go tools the plugin runs (npx, uvx), downloads or installs on the machine.

    python3 tool_versions.py      # prints them, one a line

The one home of these versions: the scripts import spec(), and a command written in a reference repeats the version —
claude/tools/scanner_pins.py in the plugin's repository fails the release when one differs. The rule (who moves a
version and when): deploy-topology/references/images.md → The scanner's version. A project's own dependency
(`npx playwright test`, `uv run pytest`) is not here: the project's lockfile sets its version. Standard library only.
"""
from __future__ import annotations

import re
import subprocess

NPM = {
    "@redocly/cli": "2.91.0",          # 2026-12-11
    "@keygraph/shannon": "3.7.0",      # 2026-12-02
    "@playwright/cli": "0.1.26",       # 2026-12-10
    "create-playwright": "1.17.139",   # 2025-10-08; run as `npm init playwright@<version>`
    "jscpd": "5.4.3",                  # 2026-11-08
    "browserslist": "4.29.6",          # 2026-11-16
    "swagger-ui-dist": "5.36.0",       # 2026-11-23; downloaded for the documentation site's API page, not run
}
PYTHON = {
    "mutmut": "3.10.0",                # 2026-12-02
    "pip-audit": "2.10.1",             # 2026-06-10
}
GO = {                                 # `go install <path>@v<version>`: repo-scaffold/assets/go/Makefile, scanners.md
    "github.com/golangci/golangci-lint/v2/cmd/golangci-lint": "2.16.0",
    "github.com/fe3dback/go-arch-lint": "1.19.3",
    "github.com/sqlc-dev/sqlc/cmd/sqlc": "1.31.1",
    "golang.org/x/tools/cmd/deadcode": "0.54.0",
    "golang.org/x/vuln/cmd/govulncheck": "1.11.0",
}
NODE = {"@redocly/cli": "22.13.0"}     # the `engines` field of the pinned version; moves with it


def spec(package: str) -> str:
    """What npx takes: <package>@<version>."""
    return f"{package}@{NPM[package]}"


def node_problem(package: str) -> str:
    """Why this machine's Node.js cannot run the package, in the user's words; empty when it can."""
    need = NODE[package]
    try:
        out = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return f"нет Node.js — нужен {need} или новее"
    found = re.match(r"v(\d+)\.(\d+)\.(\d+)", out)
    if found and tuple(map(int, found.groups())) < tuple(map(int, need.split("."))):
        return f"нужен Node.js {need} или новее, сейчас {out[1:]}"
    return ""


if __name__ == "__main__":
    print("\n".join([*map(spec, NPM), *(f"{name}=={version}" for name, version in PYTHON.items()),
                     *(f"{path}@v{version}" for path, version in GO.items())]))
