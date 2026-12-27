"""Repository setup: branches, deploy key, labels, rulesets and settings.

Applies the repository configuration that the GitHub Actions workflows in
``.github/workflows/`` rely on. Safe to re-run: existing rulesets are updated,
labels are upserted, and the existing deploy key is kept unless
``--rotate-deploy-key`` is passed.

Usage
-----
From the root of a clone of the repository::

    uv run --no-sync scripts/repo_setup.py                  # repo from `origin`
    uv run --no-sync scripts/repo_setup.py owner/repo       # explicit repo
    uv run --no-sync scripts/repo_setup.py --dry-run        # show plan only

What it does
------------
0. Pre-flight     — verifies ssh-keygen, gh CLI, and gh auth.
1. Rulesets       — loads and validates ``.github/rulesets/*.json``.
2. Branches       — creates ``dev`` from ``main`` if it does not exist.
3. Deploy key     — generates an Ed25519 key pair, registers the public half
                    as a write-enabled deploy key and stores the private half
                    as the ``DEPLOY_KEY`` Actions secret. The version-bump
                    workflow pushes to ``dev`` with it (the deploy key is a
                    bypass actor on the ``merge to dev`` ruleset).
4. Labels         — creates/updates the standard repository labels.
5. Rulesets       — creates or updates the branch rulesets and enables the
                    repository settings the rulesets expect (merge commits,
                    squash merges, auto-delete of merged head branches).

Finally the script verifies the resulting state and exits non-zero if
anything required is missing.

Branch flow: ``feature`` → ``dev`` (CI required) → ``main`` (only from ``dev``).

Requirements
------------
- ``ssh-keygen`` on PATH (ships with Git for Windows / OpenSSH)
- ``gh`` CLI installed and authenticated (``gh auth login``)
- Admin permission on the repository
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, NoReturn

BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"

OK = f"{GREEN}✓{RESET}"
WARN = f"{YELLOW}⚠{RESET}"
FAIL = f"{RED}✗{RESET}"

RULESETS_PATH = Path(".github/rulesets")
BRANCHES = ("main", "dev")
DEPLOY_KEY_TITLE_PREFIX = "repo-setup-deploy-key-"

LABELS = {
    "bug": ["#d73a4a", "Something isn't working"],
    "bump:major": ["#d93f0b", "Version bump: Major"],
    "bump:minor": ["#fbca04", "Version bump: Minor"],
    "bump:patch": ["#0e8a16", "Version bump: Patch"],
    "bumped:major": ["#f9d0c4", "Version bumped: Major"],
    "bumped:minor": ["#fef2c0", "Version bumped: Minor"],
    "bumped:patch": ["#c2e0c6", "Version bumped: Patch"],
    "Release": ["#0052cc", "Promoted from dev to main"],
    "documentation": ["#0075ca", "Improvements or additions to documentation"],
    "duplicate": ["#cfd3d7", "This issue or pull request is a duplicate of another"],
    "enhancement": ["#a2eeef", "New feature or request"],
    "wontfix": ["#ffffff", "This will not be worked on"],
    "invalid": ["#e4e669", "This doesn't seem right"],
    "question": ["#d876e3", "Further information is requested"],
    "help wanted": ["#008672", "Extra attention is needed"],
    "good first issue": ["#7057ff", "Good for newcomers"],
}

# Repository settings the rulesets depend on (allowed_merge_methods etc.)
REPO_SETTINGS = {
    "allow_merge_commit": True,
    "allow_squash_merge": True,
    "delete_branch_on_merge": True,
}


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------


def _abort(msg: str) -> NoReturn:
    print(f"\n  {FAIL} {msg}\n")
    sys.exit(1)


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8"
    )  # noqa: S603


def _gh_json(*args: str) -> Any:
    """Run ``gh api`` and return decoded JSON, aborting on failure."""
    result = _run(["gh", "api", *args])
    if result.returncode != 0:
        _abort(f"gh api {' '.join(args)} failed: {result.stderr.strip()}")
    try:
        return json.loads(result.stdout) if result.stdout.strip() else None
    except json.JSONDecodeError:
        _abort(f"GitHub returned invalid JSON for: gh api {' '.join(args)}")


def _gh_with_payload(endpoint: str, method: str, payload: dict[str, Any]) -> Any:
    """Send a JSON body (may contain nulls/booleans) via ``gh api --input``."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
        json.dump(payload, tmp)
        tmp_path = tmp.name
    try:
        return _gh_json(endpoint, "--method", method, "--input", tmp_path)
    finally:
        os.unlink(tmp_path)


# ---------------------------------------------------------------------------
# Pre-flight
# ---------------------------------------------------------------------------


def _preflight() -> None:
    if not shutil.which("ssh-keygen"):
        _abort(
            "'ssh-keygen' not found on PATH (included with Git for Windows / OpenSSH)."
        )
    print(f"        {OK} ssh-keygen: {DIM}{shutil.which('ssh-keygen')}{RESET}")

    if not shutil.which("gh"):
        _abort("GitHub CLI 'gh' not found. Install it: https://cli.github.com/")
    print(
        f"        {OK} gh: {DIM}{_run(['gh', '--version']).stdout.splitlines()[0]}{RESET}"
    )

    if _run(["gh", "auth", "status"]).returncode != 0:
        _abort("gh is not authenticated. Run 'gh auth login' and re-run this script.")
    print(f"        {OK} gh is authenticated")


def _resolve_repo(repo_arg: str | None) -> str:
    cmd = ["gh", "repo", "view", "--json", "nameWithOwner,viewerPermission"]
    if repo_arg:
        cmd.insert(3, repo_arg)
    result = _run(cmd)
    if result.returncode != 0:
        _abort(f"Repository not found or not accessible: {result.stderr.strip()}")
    info = json.loads(result.stdout)
    if info.get("viewerPermission") != "ADMIN":
        _abort(f"Admin permission on {info['nameWithOwner']} is required.")
    return str(info["nameWithOwner"])


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------


def _load_rulesets() -> dict[str, dict[str, Any]]:
    files = sorted(RULESETS_PATH.glob("*.json"))
    if not files:
        _abort(f"No ruleset files in {RULESETS_PATH}/. Run from the repository root.")
    rulesets: dict[str, dict[str, Any]] = {}
    for path in files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            _abort(f"{path} contains invalid JSON: {exc}")
        if not isinstance(payload, dict) or not payload.get("name"):
            _abort(f"{path} must be a JSON object with a 'name'.")
        for metadata_field in ("id", "source", "source_type"):
            payload.pop(metadata_field, None)
        rulesets[payload["name"]] = payload
        print(f"        {OK} {path.name} → '{payload['name']}'")
    return rulesets


def _branch_sha(slug: str, branch: str) -> str | None:
    result = _run(
        ["gh", "api", f"repos/{slug}/git/ref/heads/{branch}", "--jq", ".object.sha"]
    )
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()
    if "404" in result.stderr or "Not Found" in result.stderr:
        return None
    _abort(f"Could not inspect branch '{branch}': {result.stderr.strip()}")


def _ensure_branches(slug: str, dry_run: bool) -> None:
    main_sha = _branch_sha(slug, "main")
    if main_sha is None:
        _abort("Branch 'main' not found.")
    for branch in BRANCHES[1:]:
        if _branch_sha(slug, branch):
            print(f"        {OK} '{branch}' exists — leaving as is")
            continue
        if dry_run:
            print(
                f"        {DIM}would create '{branch}' from main ({main_sha[:7]}){RESET}"
            )
            continue
        _gh_json(
            f"repos/{slug}/git/refs",
            "--method",
            "POST",
            "-f",
            f"ref=refs/heads/{branch}",
            "-f",
            f"sha={main_sha}",
        )
        print(f"        {OK} '{branch}' created from main ({main_sha[:7]})")


def _setup_deploy_keys(slug: str) -> list[dict[str, Any]]:
    keys = _gh_json(f"repos/{slug}/keys?per_page=100") or []
    return [
        k for k in keys if str(k.get("title", "")).startswith(DEPLOY_KEY_TITLE_PREFIX)
    ]


def _secret_names(slug: str) -> set[str]:
    data = _gh_json(f"repos/{slug}/actions/secrets?per_page=100") or {}
    return {s["name"] for s in data.get("secrets", [])}


def _ensure_deploy_key(slug: str, rotate: bool, dry_run: bool) -> None:
    existing = _setup_deploy_keys(slug)
    has_secret = "DEPLOY_KEY" in _secret_names(slug)

    if len(existing) == 1 and has_secret and not rotate:
        print(f"        {OK} Deploy key and DEPLOY_KEY secret exist — preserved")
        return
    if existing and not rotate:
        _abort(
            "Deploy key state is inconsistent (missing secret or several keys). "
            "Re-run with --rotate-deploy-key."
        )
    if dry_run:
        print(
            f"        {DIM}would create deploy key + DEPLOY_KEY secret"
            f"{' and remove ' + str(len(existing)) + ' old key(s)' if existing else ''}{RESET}"
        )
        return

    with tempfile.TemporaryDirectory() as tmp_dir:
        key_path = Path(tmp_dir) / "deploy_key"
        subprocess.run(  # noqa: S603
            [
                "ssh-keygen",
                "-t",
                "ed25519",
                "-f",
                str(key_path),
                "-N",
                "",
                "-C",
                "deploy-key",
            ],
            check=True,
            capture_output=True,
        )
        public_key = key_path.with_suffix(".pub").read_text().strip()
        title = (
            DEPLOY_KEY_TITLE_PREFIX
            + hashlib.sha256(public_key.encode()).hexdigest()[:10]
        )
        added = _run(
            [
                "gh",
                "repo",
                "deploy-key",
                "add",
                str(key_path.with_suffix(".pub")),
                "-R",
                slug,
                "-t",
                title,
                "--allow-write",
            ]
        )
        if added.returncode != 0:
            _abort(f"Failed to add deploy key: {added.stderr.strip()}")
        # Pass the private key on stdin so it never appears in a process listing
        stored = subprocess.run(  # noqa: S603
            ["gh", "secret", "set", "DEPLOY_KEY", "-R", slug],
            input=key_path.read_text(),
            capture_output=True,
            text=True,
        )
        if stored.returncode != 0:
            _abort(
                f"Deploy key added but DEPLOY_KEY could not be stored: {stored.stderr.strip()}"
            )

    for old in existing:
        _gh_json(f"repos/{slug}/keys/{old['id']}", "--method", "DELETE")
    print(f"        {OK} Deploy key '{title}' added and DEPLOY_KEY secret stored")


def _sync_labels(slug: str, dry_run: bool) -> None:
    if dry_run:
        print(f"        {DIM}would upsert {len(LABELS)} labels{RESET}")
        return
    for name, (color, description) in LABELS.items():
        fields = [
            "-f",
            f"color={color.lstrip('#')}",
            "-f",
            f"description={description}",
        ]
        created = _run(
            [
                "gh",
                "api",
                "--method",
                "POST",
                f"repos/{slug}/labels",
                "-f",
                f"name={name}",
                *fields,
            ]
        )
        if created.returncode == 0:
            print(f"        {OK} Label created: {name}")
            continue
        updated = _run(
            ["gh", "api", "--method", "PATCH", f"repos/{slug}/labels/{name}", *fields]
        )
        if updated.returncode == 0:
            print(f"        {OK} Label updated: {name}")
        else:
            print(
                f"        {WARN} Could not sync label '{name}': {updated.stderr.strip()}"
            )


def _list_rulesets(slug: str) -> list[dict[str, Any]]:
    return _gh_json(f"repos/{slug}/rulesets?per_page=100") or []


def _apply_rulesets(
    slug: str, rulesets: dict[str, dict[str, Any]], dry_run: bool
) -> None:
    existing = {r["name"]: r["id"] for r in _list_rulesets(slug)}
    for name, payload in rulesets.items():
        ruleset_id = existing.get(name)
        if dry_run:
            print(
                f"        {DIM}would {'update' if ruleset_id else 'create'} ruleset '{name}'{RESET}"
            )
            continue
        if ruleset_id is None:
            _gh_with_payload(f"repos/{slug}/rulesets", "POST", payload)
        else:
            _gh_with_payload(f"repos/{slug}/rulesets/{ruleset_id}", "PUT", payload)
        print(f"        {OK} Ruleset '{name}' {'updated' if ruleset_id else 'created'}")


def _apply_repo_settings(slug: str, dry_run: bool) -> None:
    if dry_run:
        print(f"        {DIM}would set {REPO_SETTINGS}{RESET}")
        return
    # Check the PATCH response itself: an immediate GET can return stale settings.
    response = _gh_with_payload(f"repos/{slug}", "PATCH", REPO_SETTINGS)
    wrong = {
        k: response.get(k) for k, v in REPO_SETTINGS.items() if response.get(k) != v
    }
    if wrong:
        _abort(f"GitHub did not apply repository settings: {wrong}")
    print(f"        {OK} Repository settings applied: {', '.join(REPO_SETTINGS)}")


def _verify(slug: str, expected_rulesets: set[str]) -> None:
    missing = [b for b in BRANCHES if _branch_sha(slug, b) is None]
    if missing:
        _abort(f"Verification failed; missing branches: {', '.join(missing)}")
    if "DEPLOY_KEY" not in _secret_names(slug):
        _abort("Verification failed; DEPLOY_KEY secret is missing.")
    keys = _setup_deploy_keys(slug)
    if len(keys) != 1 or keys[0].get("read_only") is True:
        _abort(
            "Verification failed; expected exactly one write-enabled setup deploy key."
        )
    active = {
        r["name"] for r in _list_rulesets(slug) if r.get("enforcement") == "active"
    }
    if expected_rulesets - active:
        _abort(
            f"Verification failed; inactive/missing rulesets: {expected_rulesets - active}"
        )
    print(f"        {OK} Branches, deploy key, secret, rulesets and settings verified")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "repo", nargs="?", help="owner/repo or URL (default: the clone's origin)"
    )
    parser.add_argument(
        "--rotate-deploy-key",
        action="store_true",
        help="Replace the setup deploy key and update DEPLOY_KEY.",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Show what would change; change nothing."
    )
    args = parser.parse_args()

    print(
        f"\n{BOLD}═══ Repository Setup{' (dry run)' if args.dry_run else ''} ═══{RESET}\n"
    )

    print(f"  {BOLD}Pre-flight{RESET}")
    _preflight()
    slug = _resolve_repo(args.repo)
    print(f"        {OK} Repository: {slug}\n")

    print(f"  {BOLD}Step 1/5  Loading rulesets{RESET}")
    rulesets = _load_rulesets()
    print()

    print(f"  {BOLD}Step 2/5  Branches{RESET}")
    _ensure_branches(slug, args.dry_run)
    print()

    print(f"  {BOLD}Step 3/5  Deploy key{RESET}")
    _ensure_deploy_key(slug, args.rotate_deploy_key, args.dry_run)
    print()

    print(f"  {BOLD}Step 4/5  Labels{RESET}")
    _sync_labels(slug, args.dry_run)
    print()

    print(f"  {BOLD}Step 5/5  Rulesets & repository settings{RESET}")
    _apply_repo_settings(slug, args.dry_run)
    _apply_rulesets(slug, rulesets, args.dry_run)
    print()

    if args.dry_run:
        print(f"{OK} Dry run complete — nothing was changed.\n")
        return

    print(f"  {BOLD}Verifying{RESET}")
    _verify(slug, set(rulesets))
    print(f"\n{OK} All done!\n")


if __name__ == "__main__":
    main()
