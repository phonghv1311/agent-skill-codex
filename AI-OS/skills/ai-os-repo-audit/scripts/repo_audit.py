"""Collect public GitHub metadata or score a saved AI-OS repository audit."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


REGISTRY = Path(__file__).resolve().parents[2] / "ai-os-guardian" / "references" / "registry.json"
HOSTS = {"api.github.com", "github.com", "api.scorecard.dev", "api.securityscorecards.dev"}
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
DETAIL = {"gitleaks/gitleaks", "google/osv-scanner", "aquasecurity/trivy", "semgrep/semgrep", "obra/superpowers"}
CHECKS = {"CI-Tests", "Code-Review", "Security-Policy", "Vulnerabilities", "Signed-Releases"}


def public_url(url):
    parsed = urlsplit(url)
    return (
        parsed.scheme == "https" and parsed.netloc in HOSTS
        and not parsed.username and not parsed.password
    )


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not public_url(newurl):
            raise URLError("redirect outside public evidence hosts")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def request(url, timeout, *, json_body=True):
    if not public_url(url):
        raise ValueError("URL is outside the public evidence hosts.")
    headers = {"User-Agent": "AI-OS-public-repo-audit/2"}
    if urlsplit(url).netloc == "api.github.com":
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
    try:
        with build_opener(PublicRedirect()).open(Request(url, headers=headers), timeout=timeout) as response:
            if not json_body:
                return response.geturl(), None
            data = response.read(2_000_001)
            if len(data) > 2_000_000:
                return None, "response too large"
            return json.loads(data), None
    except HTTPError as error:
        return None, f"HTTP {error.code}"
    except (OSError, ValueError) as error:
        return None, type(error).__name__


def verify_repo(value):
    if not REPO.fullmatch(value) or any(part in {".", ".."} for part in value.split("/")):
        raise ValueError("Expected a public GitHub owner/repository identifier.")
    return quote(value, safe="/-_.")


def scorecard_for(canonical, timeout):
    slug = verify_repo(canonical)
    for host in ("api.scorecard.dev", "api.securityscorecards.dev"):
        source = f"https://{host}/projects/github.com/{slug}"
        item, error = request(source, timeout)
        if isinstance(item, dict) and isinstance(item.get("score"), (int, float)) and 0 <= item["score"] <= 10:
            return {
                "scorecard_source": source,
                "scorecard": {"score": item["score"], "date": item.get("date"),
                              "commit": item.get("repo", {}).get("commit"),
                              "checks": {check["name"]: check["score"] for check in item.get("checks", [])
                                         if check["name"] in CHECKS}},
            }
    return {"scorecard_source": source, "scorecard_error": error or "unavailable"}


def collect_entry(candidate, timeout, github_only=False):
    repo = candidate["name"]
    slug = verify_repo(repo)
    base = f"https://api.github.com/repos/{slug}"
    result = {"requested": repo, "metadata_source": base}
    data, error = request(base, timeout)
    if error:
        return {**result, "metadata_error": error}
    canonical = data["full_name"]
    slug = verify_repo(canonical)
    license_info = data.get("license") or {}
    result.update(
        canonical=canonical,
        owner=data["owner"]["login"],
        owner_type=data["owner"]["type"],
        url=f"https://github.com/{slug}",
        stars=data["stargazers_count"],
        forks=data["forks_count"],
        pushed_at=data["pushed_at"],
        archived=data["archived"],
        disabled=data["disabled"],
        default_branch=data["default_branch"],
        license=license_info.get("spdx_id"),
    )
    release_url = result["url"] + "/releases/latest"
    result["release_source"] = release_url
    latest, error = request(release_url, timeout, json_body=False)
    tag = urlsplit(latest).path.partition("/releases/tag/")[2] if latest else ""
    result["latest_release"] = unquote(tag) if tag else None
    if error:
        result["release_error"] = error
    if github_only:
        result["scorecard_error"] = "excluded by GitHub-only scope"
    else:
        result.update(scorecard_for(canonical, timeout))
    if repo in DETAIL:
        canonical_api = f"https://api.github.com/repos/{slug}"
        community, error = request(canonical_api + "/community/profile", timeout)
        if isinstance(community, dict):
            policy = (community.get("files") or {}).get("security_policy") or {}
            result["security_policy"] = policy.get("html_url")
        else:
            result["security_policy_error"] = error or "unavailable"
        advisories, error = request(canonical_api + "/security-advisories?per_page=30", timeout)
        if isinstance(advisories, list):
            result["public_advisories_page"] = [
                {key: advisory.get(key) for key in ("ghsa_id", "severity", "published_at", "html_url")}
                for advisory in advisories
            ]
        else:
            result["advisories_error"] = error or "unavailable"
        release, error = request(canonical_api + "/releases/latest", timeout)
        if isinstance(release, dict) and "tag_name" in release:
            result["latest_release"] = release["tag_name"]
            result["release_source"] = canonical_api + "/releases/latest"
            result["release_asset_digests"] = sum(str(asset.get("digest") or "").startswith("sha256:")
                                                    for asset in release.get("assets", []))
        else:
            result["release_api_error"] = error or "unavailable"
    return result


def collect(candidates, timeout, github_only=False):
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda item: collect_entry(item, timeout, github_only), candidates))
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    source = "GitHub REST and release pages"
    if not github_only:
        source += ", OpenSSF public API"
    return {"checked_at": now, "source": source, "repositories": results}


def score(entry, weights, checked_at):
    if set(weights) != {"security", "source", "permissions", "maintenance", "quality",
                        "adoption", "license_docs", "platform"} or any(
        type(value) is not int or value < 0 for value in weights.values()
    ) or sum(weights.values()) != 100:
        raise ValueError("Scoring weights must be nonnegative integers totaling 100.")
    fractions = dict.fromkeys(weights, 0.0)
    if entry.get("canonical"):
        fractions["source"] = 0.75 if entry["canonical"].lower() == entry["requested"].lower() else 0.5
        stars, forks = entry.get("stars", 0), entry.get("forks", 0)
        fractions["adoption"] = min(0.8, 0.2 * sum(stars >= limit for limit in (100, 1000, 5000))
                                    + 0.1 * sum(forks >= limit for limit in (50, 500)))
        if entry.get("license") not in {None, "NOASSERTION", "OTHER"}:
            fractions["license_docs"] = 0.5
        if not entry.get("archived") and not entry.get("disabled") and entry.get("pushed_at"):
            days = (datetime.fromisoformat(checked_at) - datetime.fromisoformat(entry["pushed_at"].replace("Z", "+00:00"))).days
            fractions["maintenance"] = (0.75 if -1 <= days <= 90 else 0.4 if 90 < days <= 365 else 0.1)
        scorecard = entry.get("scorecard") or {}
        if "score" in scorecard:
            fractions["security"] = 0.45 * scorecard["score"] / 10
        if entry.get("security_policy"):
            fractions["security"] += 0.1
        checks = scorecard.get("checks", {})
        fractions["quality"] = sum(max(0, checks.get(check, 0)) for check in ("CI-Tests", "Code-Review")) / 30
        # An explicit exact-version review can supplement the public snapshot.
        for category, review in entry.get("manual_review", {}).items():
            fraction = review.get("fraction")
            if (
                category not in fractions or type(fraction) not in {int, float} or not 0 <= fraction <= 1
                or not isinstance(review.get("evidence"), list) or not review["evidence"]
                or not all(isinstance(item, str) and item.strip() for item in review["evidence"])
                or not review.get("version") or not review.get("verified_at")
            ):
                raise ValueError("Manual scoring requires a category, fraction, exact version, date and evidence.")
            fractions[category] = fraction
    points = {key: round(weights[key] * fractions[key], 2) for key in weights}
    total = round(sum(points.values()), 2)
    hard_block = entry.get("archived") or entry.get("disabled") or not entry.get("canonical")
    status = ("BLOCKED" if hard_block else "ELIGIBLE_PENDING_GATES" if total >= 85 else
              "MANUAL_REVIEW" if total >= 70 else "DO_NOT_AUTO_INTEGRATE")
    return {"score": total, "points": points, "classification": status}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("collect", help="Retrieve public repository identifiers. Makes HTTPS requests.")
    fetch.add_argument("--timeout", type=float, default=7)
    scope = fetch.add_mutually_exclusive_group(required=True)
    scope.add_argument("--repo", action="append", help="Limit collection to a repository in the registry.")
    scope.add_argument("--all", action="store_true", help="Collect all registry entries.")
    fetch.add_argument("--github-only", action="store_true", help="Skip OpenSSF requests.")
    report = commands.add_parser("score", help="Score an existing snapshot without network access.")
    report.add_argument("snapshot", type=Path)
    refresh = commands.add_parser("scorecards", help="Refresh only public OpenSSF data in a snapshot.")
    refresh.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        registry = json.loads(args.registry.read_bytes())
        if args.command == "collect":
            allowed = {item["name"].lower(): item for item in registry["candidates"]}
            entries = list(allowed.values()) if not args.repo else [allowed[name.lower()] for name in args.repo]
            if not 1 <= args.timeout <= 30:
                raise ValueError("Timeout must be between 1 and 30 seconds.")
            result = collect(entries, args.timeout, args.github_only)
        elif args.command == "score":
            snapshot = json.loads(args.snapshot.read_bytes())
            result = [{**entry, **score(entry, registry["weights"], snapshot["checked_at"])}
                      for entry in snapshot["repositories"]]
        else:
            result = json.loads(args.snapshot.read_bytes())
            def refresh_entry(entry):
                if not entry.get("canonical"):
                    return entry
                previous = {key: value for key, value in entry.items() if not key.startswith("scorecard")}
                return {**previous, **scorecard_for(entry["canonical"], 5)}
            with ThreadPoolExecutor(max_workers=5) as pool:
                result["repositories"] = list(pool.map(refresh_entry, result["repositories"]))
        sys.stdout.buffer.write((json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode())
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f"Repository audit could not complete ({type(error).__name__}).", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
