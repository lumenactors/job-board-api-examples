# Greenhouse, Lever and Ashby job board API: working examples

Companies that hire with Greenhouse, Lever or Ashby publish their open jobs through a public API. No key, no login, no browser.
This repo has short Python scripts that read all three into the same columns, and the details the three APIs differ in.

| You want | Use | Cost |
|---|---|---|
| The jobs of companies you know | [`job_boards.py`](job_boards.py) | free |
| Which of those jobs are new or closed since yesterday | [`new_and_closed.py`](new_and_closed.py) | free |
| A search of 19,000+ companies you do not have to list | [`all_companies.py`](all_companies.py) | $2.00 per 1,000 jobs, uses our Apify Actor |
| A remote job board in Google Sheets that updates itself | [`n8n-remote-job-board.json`](n8n-remote-job-board.json) | $2.00 per 1,000 jobs, uses our Apify Actor |

Python 3.9 or newer, nothing to install.

```bash
python job_boards.py greenhouse:figma lever:palantir ashby:notion --csv > jobs.csv
python new_and_closed.py greenhouse:figma lever:palantir ashby:notion     # run it once a day
```

## The three APIs

```bash
curl "https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true&pay_transparency=true"
curl "https://api.lever.co/v0/postings/palantir?mode=json&limit=100"
curl "https://api.ashbyhq.com/posting-api/job-board/notion?includeCompensation=true"
```

The name in the address is the last part of the company's job board: `job-boards.greenhouse.io/figma`, `jobs.lever.co/palantir`,
`jobs.ashbyhq.com/notion`.

| | Greenhouse | Lever | Ashby |
|---|---|---|---|
| Jobs are in | `jobs` | the answer itself is the list | `jobs` |
| Title | `title` | `text` | `title` |
| Posted on | `first_published` | `createdAt`, in milliseconds | `publishedAt` |
| Place | `location.name` | `categories.allLocations` | `location` and `secondaryLocations` |
| Remote | no field, only words in the place | `workplaceType` | `workplaceType` |
| Pay | `pay_input_ranges`, in cents, with `pay_transparency=true` | `salaryRange` | `compensation.summaryComponents`, with `includeCompensation=true` |
| Text | `content`, HTML that is escaped once more | `descriptionPlain`, `lists` and `additionalPlain` | `descriptionPlain` |
| More than one page | no | yes: `skip` and `limit` | no |
| Unknown company | 404 | 404 | 404 |

Official documentation: [Greenhouse](https://developers.greenhouse.io/job-board.html),
[Lever](https://github.com/lever/postings-api), [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api).

## What goes wrong most often

- **Greenhouse `updated_at` is not the posting date.** It changes with every edit. Use `first_published`.
- **Ashby answers 403 to a program that does not say who it is.** Python's `urllib` runs into this; send any `User-Agent` header.
- **Ashby `isRemote` is often true for a hybrid job** (621 of OpenAI's 891 jobs on 23 December 2026). Look at `workplaceType` first.
- **Lever puts only the introduction in `descriptionPlain`.** Requirements and tasks are in `lists`, often with the pay in `additionalPlain`.
- **A board you could not read is not a board without jobs.** Do not mark jobs as closed after an error. `new_and_closed.py` keeps the
  old list in that case, and warns when a board is suddenly empty.
- **A job can have several pay ranges**, one per region. The scripts take the first.
- **Pay can be per hour or per year.** The scripts do not convert it.

Read each board at most a few times a day, one after the other.

## When you do not have a list of companies

The three APIs answer for one company at a time; none of them has a search across companies. If you need "all data engineer jobs in
Germany", someone has to know the companies first. We keep a daily index of about 19,000 companies on Greenhouse, Lever, Ashby,
Teamtailor and Personio, and sell the search as two Apify Actors:

- [ATS Jobs](https://apify.com/lumen-actors/ats-jobs): search by title, place, pay, technology and date, or only what is new and
  what closed since your last run.
- [Remote Jobs](https://apify.com/lumen-actors/remote-jobs): remote jobs by the country you can work from.

```bash
export APIFY_TOKEN=...
python all_companies.py "data engineer" --place Germany --max 20      # at most $0.04
```

Apify's free plan includes $5 of usage a month. If the companies you need fit in a list, the free scripts above are enough.
Not covered: Workday, iCIMS and SmartRecruiters.

---

MIT license. Made by Lumen Actors. Not affiliated with Greenhouse, Lever, Ashby, n8n or Apify; their names are trademarks of their owners.
