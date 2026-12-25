"""Search the open jobs of 19,000+ companies at once, without a list of companies. Uses our paid Actor "ATS Jobs" on Apify.

    export APIFY_TOKEN=...            # apify.com > Settings > API & Integrations
    python all_companies.py "data engineer" --remote --max 20

$2.00 per 1,000 jobs on Apify's free plan, which includes $5 of usage a month. 20 jobs cost $0.04.
"""
import argparse
import json
import os
import urllib.request

ACTOR = "lumen-actors~ats-jobs"  # remote jobs by the country you work from: lumen-actors~remote-jobs


def search(token, **search_input):
    """The rows of one run. Waits until the run is done (at most 5 minutes)."""
    request = urllib.request.Request(
        f"https://api.apify.com/v2/acts/{ACTOR}/run-sync-get-dataset-items", json.dumps(search_input).encode(),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=330) as response:
        return json.load(response)


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("title", nargs="+", help="words of the job title")
    args.add_argument("--place", action="append", default=[], help="Germany, London, California, ...")
    args.add_argument("--remote", action="store_true")
    args.add_argument("--days", type=int, default=7, help="posted within this many days")
    args.add_argument("--max", type=int, default=20, help="at most this many jobs, so also what it costs at most")
    a = args.parse_args()
    for job in search(os.environ["APIFY_TOKEN"], keywords=[" ".join(a.title)], locations=a.place, remote="remote" if a.remote else "any",
                      postedWithinDays=a.days, maxResults=a.max):
        pay = f"{job['salary_currency']} {job['salary_min']:,.0f}-{job['salary_max']:,.0f}" if job.get("salary_min") and job.get("salary_max") else ""
        print(job["posted_at"], "|", job["company"], "|", job["title"], "|", job["location"], "|", pay, "|", job["url"])


if __name__ == "__main__":
    main()
