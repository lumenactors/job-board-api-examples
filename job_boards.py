"""Read the open jobs of a company from its public Greenhouse, Lever or Ashby job board. Python 3.9+, no packages, no key.

    python job_boards.py greenhouse:figma lever:palantir ashby:notion            # JSON lines
    python job_boards.py greenhouse:figma ashby:notion --csv > jobs.csv

The last part of a job board's address is its name: job-boards.greenhouse.io/figma, jobs.lever.co/palantir,
jobs.ashbyhq.com/notion. Lever boards in the EU (jobs.eu.lever.co/...) are written as lever-eu:name.
"""
import csv
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

FIELDS = ["ats", "board", "job_id", "title", "location", "remote", "department", "salary_min", "salary_max", "salary_currency", "posted_at", "url", "text"]


def get(url, tries=3):
    request = urllib.request.Request(url, headers={"User-Agent": "job-board-api-examples"})
    for n in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503) or n == tries - 1:
                raise
            time.sleep(5 * (n + 1))


def plain(markup):
    text = re.sub(r"<(?:br|/p|/li|/h\d|/div)[^>]*>", "\n", markup or "", flags=re.I)
    return re.sub(r"\n\s*\n+", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", text))).strip()


def greenhouse(board):
    data = get(f"https://boards-api.greenhouse.io/v1/boards/{urllib.parse.quote(board)}/jobs?content=true&pay_transparency=true")
    for job in data["jobs"]:
        place = (job.get("location") or {}).get("name") or ""
        pay = (job.get("pay_input_ranges") or [{}])[0]  # in cents; a job can have one range per region
        yield {
            "job_id": str(job["id"]), "title": job["title"].strip(), "location": place,
            "remote": "remote" in place.lower() or None,  # Greenhouse has no remote field: None means "not stated"
            "department": ", ".join(d["name"] for d in job.get("departments") or []),
            "salary_min": pay["min_cents"] / 100 if pay.get("min_cents") else None,
            "salary_max": pay["max_cents"] / 100 if pay.get("max_cents") else None,
            "salary_currency": pay.get("currency_type"),
            "posted_at": (job.get("first_published") or "")[:10] or None,  # updated_at changes with every edit
            "url": job["absolute_url"],
            "text": plain(html.unescape(job.get("content") or "")),  # the HTML itself is escaped once more
        }


def lever(board, host="api.lever.co"):
    skip = 0
    while True:
        page = get(f"https://{host}/v0/postings/{urllib.parse.quote(board)}?mode=json&limit=100&skip={skip}")
        for job in page:
            facts, pay = job.get("categories") or {}, job.get("salaryRange") or {}
            yield {
                "job_id": job["id"], "title": job["text"].strip(), "location": "; ".join(facts.get("allLocations") or [facts.get("location") or ""]),
                "remote": {"remote": True, "hybrid": False, "onsite": False, "on-site": False}.get(job.get("workplaceType")),
                "department": facts.get("department") or facts.get("team"),
                "salary_min": pay.get("min"), "salary_max": pay.get("max"), "salary_currency": pay.get("currency"),
                "posted_at": datetime.fromtimestamp(job["createdAt"] / 1000, timezone.utc).date().isoformat(),
                "url": job["hostedUrl"],
                "text": "\n\n".join(filter(None, [job.get("descriptionPlain"), *(f"{x['text']}\n{plain(x['content'])}" for x in job.get("lists") or []), job.get("additionalPlain")])),
            }
        if len(page) < 100:
            return
        skip += 100


def ashby(board):
    data = get(f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(board)}?includeCompensation=true")
    for job in data["jobs"]:
        if job.get("isListed") is False:
            continue
        parts = (job.get("compensation") or {}).get("summaryComponents") or []
        pay = next((p for p in parts if p.get("compensationType") == "Salary"), {})
        yield {
            "job_id": job["id"], "title": job["title"].strip(),
            "location": "; ".join([job.get("location") or "", *(x["location"] for x in job.get("secondaryLocations") or [])]),
            "remote": job["workplaceType"] == "Remote" if job.get("workplaceType") else job.get("isRemote"),  # isRemote is also true for hybrid jobs
            "department": job.get("department"),
            "salary_min": pay.get("minValue"), "salary_max": pay.get("maxValue"), "salary_currency": pay.get("currencyCode"),
            "posted_at": (job.get("publishedAt") or "")[:10] or None, "url": job["jobUrl"], "text": job.get("descriptionPlain") or "",
        }


SYSTEMS = {"greenhouse": greenhouse, "lever": lever, "lever-eu": lambda board: lever(board, "api.eu.lever.co"), "ashby": ashby}


def read(name):
    """All open jobs of one board, for example read("greenhouse:figma")."""
    system, _, board = name.partition(":")
    if system not in SYSTEMS or not board:
        raise ValueError(f"{name!r} is not a board: write greenhouse:figma, lever:palantir or ashby:notion")
    return [{"ats": system, "board": board, **job} for job in SYSTEMS[system](board)]


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not names:
        sys.exit(__doc__)
    table = csv.DictWriter(sys.stdout, FIELDS) if "--csv" in sys.argv else None
    if table:
        table.writeheader()
    for name in names:
        try:
            jobs = read(name)
        except (ValueError, urllib.error.URLError) as error:
            print(f"{name}: {error}", file=sys.stderr)
            continue
        print(f"{name}: {len(jobs)} open jobs", file=sys.stderr)
        for job in jobs:
            table.writerow(job) if table else print(json.dumps(job, ensure_ascii=False))
        time.sleep(1)  # one board at a time, unhurried


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # the reader (head, for example) had enough
        sys.stderr.close()
