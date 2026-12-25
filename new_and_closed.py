"""Which jobs are new and which closed since the last run? Run it once a day.

    python new_and_closed.py greenhouse:figma lever:palantir ashby:notion

The jobs of the last run are kept in jobs-seen.json. The first run only fills that file.
"""
import json
import sys
import time
import urllib.error
from pathlib import Path

from job_boards import read

STATE = Path("jobs-seen.json")


def main():
    before = json.loads(STATE.read_text()) if STATE.exists() else {}
    for name in sys.argv[1:]:
        try:
            now = {job["job_id"]: {"title": job["title"], "location": job["location"], "url": job["url"]} for job in read(name)}
        except (ValueError, urllib.error.URLError) as error:
            print(f"{name}: not read ({error}), nothing changed")  # a board we could not read does not mean its jobs closed
            continue
        old = before.get(name)
        if old and not now:
            print(f"{name}: empty today. Check it before you take {len(old)} jobs down")
            continue
        if old is None:
            print(f"{name}: first run, {len(now)} open jobs noted")
        else:
            for key in now.keys() - old.keys():
                print("NEW   ", name, "|", now[key]["title"], "|", now[key]["location"], "|", now[key]["url"])
            for key in old.keys() - now.keys():
                print("CLOSED", name, "|", old[key]["title"], "|", old[key]["url"])
        before[name] = now
        STATE.write_text(json.dumps(before, indent=1))
        time.sleep(1)


if __name__ == "__main__":
    main()
