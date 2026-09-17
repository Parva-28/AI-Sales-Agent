"""
Makes a fresh deployment ready for judges WITHOUT inventing any data.

It talks to a running KHOJ.AI API over HTTP exactly as a browser would: it registers the accounts
you describe in a JSON file, lets the AI build each profile from the real website / CV text you
supply, publishes the individual's profile, and runs one real discovery so the company lands on
real leads with working source links. Nothing is written straight into the database, and no rows
are fabricated — if you give it nothing real, it creates nothing.

    cd backend
    cp ../samples/demo-accounts.example.json demo-accounts.json   # then fill in your real details
    PYTHONPATH=. .venv/Scripts/python scripts/prepare_demo_accounts.py \
        --base-url https://khoj-api.onrender.com/api/v1 --config demo-accounts.json

It prints a credentials block at the end to paste into the README and the submission form.
Accounts that already exist are reused, so the script is safe to run twice.
"""
import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

import httpx

TIMEOUT = httpx.Timeout(600.0, connect=30.0)


async def register_or_login(c: httpx.AsyncClient, acc: dict) -> str | None:
    payload = {"name": acc["name"], "email": acc["email"], "password": acc["password"],
               "accountType": acc["accountType"], "companyName": acc.get("companyName", "")}
    r = await c.post("/auth/register", json=payload)
    if r.status_code == 200:
        print(f"  registered {acc['email']}")
        return r.json()["token"]
    if r.status_code == 409:
        r = await c.post("/auth/login", json={"email": acc["email"], "password": acc["password"]})
        if r.status_code == 200:
            print(f"  already existed, signed in: {acc['email']}")
            return r.json()["token"]
    print(f"  FAILED for {acc['email']}: {r.status_code} {r.text[:200]}")
    return None


async def analyze(c: httpx.AsyncClient, headers: dict, acc: dict, config_dir: Path) -> bool:
    """Feeds the real website and/or the real CV or description text to the AI."""
    description = acc.get("description", "")
    cv_path = acc.get("cvTextFile")
    if cv_path:
        path = Path(cv_path)
        if not path.is_absolute():
            path = config_dir / path  # paths are relative to the config file, not the shell's folder
        try:
            description = (description + "\n\n" + path.read_text(encoding="utf-8")).strip()
        except OSError as e:
            print(f"  cvTextFile could not be read ({path}): {e}. Fix the path and run again — skipped.")
            return False
    website = acc.get("website", "")
    if not (website or description):
        print("  nothing to analyze (give a website, a description or a cvTextFile) — skipped")
        return False
    t0 = time.time()
    r = await c.post("/business/analyze", headers=headers, data={"website": website, "description": description})
    if r.status_code != 200:
        print(f"  analyze FAILED: {r.status_code} {r.text[:200]}")
        return False
    body = r.json()
    profile = body.get("profile", body)
    print(f"  AI profile built in {time.time() - t0:.0f}s: {profile.get('companyName')} — {profile.get('industry')}")
    return True


async def publish_profile(c: httpx.AsyncClient, headers: dict) -> None:
    r = await c.put("/talent/me", headers=headers, json={"published": True, "availability": "open"})
    if r.status_code == 200:
        p = r.json()
        print(f"  visible to companies: {p.get('headline')}")
    else:
        print(f"  could not publish profile: {r.status_code} {r.text[:200]}")


async def run_discovery(c: httpx.AsyncClient, headers: dict, sources: list[str], minutes: int) -> None:
    r = await c.post("/discovery/run", headers=headers, json={"sources": sources, "minFit": 40, "globalSearch": True})
    if r.status_code != 202:
        print(f"  discovery did not start: {r.status_code} {r.text[:200]}")
        return
    run_id = r.json()["id"]
    deadline = time.time() + minutes * 60
    run = {}
    while time.time() < deadline:
        await asyncio.sleep(5)
        run = (await c.get(f"/discovery/runs/{run_id}", headers=headers)).json()
        if run.get("status") != "running":
            break
    print(f"  discovery {run.get('status')}: scanned {run.get('recordsScanned')}, "
          f"created {run.get('leadsCreated')} leads, error={run.get('error')}")


async def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    ap.add_argument("--config", default="demo-accounts.json")
    ap.add_argument("--discovery-minutes", type=int, default=6, help="how long to wait for the discovery run")
    ap.add_argument("--skip-discovery", action="store_true")
    args = ap.parse_args()

    config_path = Path(args.config).resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    accounts = config["accounts"]
    sources = config.get("discoverySources", ["ted", "ukcf", "freelancer", "remotive", "jobicy", "hackernews"])
    created: list[tuple[dict, str]] = []

    async with httpx.AsyncClient(base_url=args.base_url.rstrip("/"), timeout=TIMEOUT) as c:
        health = await c.get("/health")
        print(f"API {args.base_url}: {health.json() if health.status_code == 200 else health.status_code}\n")

        for acc in accounts:
            print(f"{acc['accountType']}: {acc['name']}")
            token = await register_or_login(c, acc)
            if not token:
                continue
            headers = {"Authorization": f"Bearer {token}"}
            analyzed = await analyze(c, headers, acc, config_path.parent)
            if acc["accountType"] == "individual" and analyzed and acc.get("publishProfile", True):
                await publish_profile(c, headers)
            if acc["accountType"] == "business" and analyzed and not args.skip_discovery and acc.get("runDiscovery", True):
                await run_discovery(c, headers, sources, args.discovery_minutes)
            created.append((acc, token))
            print()

        # What a company actually sees once the individuals are published.
        for acc, token in created:
            if acc["accountType"] != "business":
                continue
            r = await c.post("/talent/search", headers={"Authorization": f"Bearer {token}"},
                             json={"roleTitle": config.get("checkRole", ""), "rank": False})
            if r.status_code == 200:
                print(f"{acc['name']} can see {r.json().get('poolSize')} people open to work")

    print("\n--- paste into the README and the submission form ---")
    for acc, _ in created:
        role = "Admin" if acc.get("isAdmin") else ("Company" if acc["accountType"] == "business" else "Individual")
        print(f"{role}: {acc['email']} / {acc['password']}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
