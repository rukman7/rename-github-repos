#!/usr/bin/env python3
import argparse
import os
import re
import sys
import time
import requests

GITHUB_API = "https://api.github.com"


def slugify_repo_name(name: str) -> str:
    """
    Convert a repo name to:
      - lowercase
      - spaces, underscores, and dots -> hyphen
      - remove characters not [a-z0-9-]
      - collapse multiple hyphens
      - strip leading/trailing hyphens
    """
    s = name.lower()
    s = re.sub(r"[ \t._]+", "-", s)
    s = re.sub(r"[^a-z0-9-]", "", s)
    s = re.sub(r"-{2,}", "-", s)
    s = s.strip("-")
    return s or name.lower()  # fallback: never return empty string


def get_repos(owner_type: str, owner: str, session: requests.Session):
    """
    Fetch all repos for a user or org, handling pagination.
    """
    if owner_type == "user":
        url = f"{GITHUB_API}/users/{owner}/repos"
    else:
        url = f"{GITHUB_API}/orgs/{owner}/repos"

    params = {"per_page": 100, "page": 1}
    repos = []

    while True:
        resp = session.get(url, params=params)
        if resp.status_code != 200:
            print(f"ERROR: Failed to fetch repos: {resp.status_code} {resp.text}", file=sys.stderr)
            sys.exit(1)
        data = resp.json()
        if not data:
            break
        repos.extend(data)
        params["page"] += 1

    return repos


def repo_exists(owner: str, name: str, session: requests.Session) -> bool:
    """
    Check if a repo with this name already exists in the same owner.
    """
    url = f"{GITHUB_API}/repos/{owner}/{name}"
    resp = session.get(url)
    return resp.status_code == 200


def rename_repo(owner: str, old_name: str, new_name: str, session: requests.Session, dry_run: bool):
    """
    Rename a single repository.
    """
    if dry_run:
        print(f"[DRY-RUN] Would rename: {owner}/{old_name} -> {owner}/{new_name}")
        return

    url = f"{GITHUB_API}/repos/{owner}/{old_name}"
    payload = {"name": new_name}
    resp = session.patch(url, json=payload)
    if resp.status_code == 200:
        print(f"[OK] Renamed: {owner}/{old_name} -> {owner}/{new_name}")
    else:
        print(f"[ERROR] Failed to rename {owner}/{old_name} -> {owner}/{new_name}: "
              f"{resp.status_code} {resp.text}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(
        description="Rename GitHub repositories to a standard hyphenated, lowercase convention."
    )
    parser.add_argument(
        "--owner-type",
        choices=["user", "org"],
        required=True,
        help="Whether the owner is a 'user' or an 'org'.",
    )
    parser.add_argument(
        "--owner",
        required=True,
        help="GitHub username or organization name.",
    )
    parser.add_argument(
        "--token",
        help="GitHub Personal Access Token (or set GITHUB_TOKEN env var).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually perform the rename. Without this, script runs in dry-run mode.",
    )
    parser.add_argument(
        "--include-archived",
        action="store_true",
        help="Include archived repositories (default: skip).",
    )

    args = parser.parse_args()

    token = args.token or os.getenv("GITHUB_TOKEN")
    if not token:
        print("ERROR: Please provide a token via --token or GITHUB_TOKEN environment variable.", file=sys.stderr)
        sys.exit(1)

    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    })

    repos = get_repos(args.owner_type, args.owner, session)
    print(f"Found {len(repos)} repositories under {args.owner_type} '{args.owner}'")

    dry_run = not args.apply

    for r in repos:
        name = r["name"]
        archived = r.get("archived", False)

        if archived and not args.include_archived:
            print(f"[SKIP] {args.owner}/{name} (archived)")
            continue

        new_name = slugify_repo_name(name)

        if new_name == name:
            print(f"[OK] {args.owner}/{name} already compliant")
            continue

        # Avoid collisions
        if repo_exists(args.owner, new_name, session):
            print(f"[WARN] Target name already exists for {args.owner}/{name} -> {new_name}. Skipping.")
            continue

        rename_repo(args.owner, name, new_name, session, dry_run)

        # Small delay to avoid rate-limiting / abuse detection
        time.sleep(0.3)


if __name__ == "__main__":
    main()

