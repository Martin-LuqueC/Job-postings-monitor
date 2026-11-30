# Job Postings Monitor

A small, free tool that checks the career sites of a list of companies once a day
and emails you the **new** finance jobs in the United States.

It runs by itself every morning at 7:00 am with Windows Task Scheduler and sends a
single email. It costs nothing to run: no paid services, no AI APIs.

> **Built with Claude.** The code in this repository was written with the help of
> Claude, an AI assistant by Anthropic, working step by step with the repository owner.

## What it does

1. Reads the list of companies from `companies.yaml`.
2. For each company, asks the company's **official public job feed** for open jobs.
3. Keeps only jobs whose title matches your keywords (and none of your excluded words).
4. Keeps only jobs in the United States (on-site, hybrid or remote).
5. Drops jobs that are too old or that ask for too many years of experience.
6. Skips jobs it already emailed you before (they are remembered in `seen_jobs.json`).
7. Sends one email with the new jobs, grouped by company: title, location, posting
   date, years of experience asked and the link to apply.
8. If there is nothing new, it sends no email.

Companies whose career site has no public job feed are listed as **not supported**
at the bottom of the email, so you know to check them by hand. The tool never tries
to get around blocks or CAPTCHAs, and it waits between requests to be polite.

## Supported job systems

| System | Example companies |
|---|---|
| Greenhouse | Stripe, Databricks, Datadog, Airbnb |
| Lever | Spotify |
| Ashby | Snowflake |
| SmartRecruiters | ServiceNow, Western Digital |
| Workday | Nvidia, Salesforce, PayPal, Capital One |
| Eightfold | Microsoft, Qualcomm, Netflix, NetApp |
| Oracle Recruiting Cloud | JPMorgan Chase, Dell, American Express |
| Jibe | AMD |
| Atlassian (own feed) | Atlassian |

## Project layout

| File or folder | What it is |
|---|---|
| `companies.yaml` | The companies to watch and the job system each one uses |
| `config.yaml` | Your keywords and filters (title words, years, age, location) |
| `seen_jobs.json` | Jobs already emailed (updated automatically after each run) |
| `main.py` | The program you run |
| `monitor/` | The code: one file per job system in `monitor/sources/` |
| `run_daily.ps1` | The daily run on your computer (started by Windows Task Scheduler) |
| `.github/workflows/daily.yml` | Optional manual run on GitHub Actions |
| `.env.example` | Template for your email settings on your own computer |

## How to change the keywords

Open `config.yaml`. You do not need to touch any code.

- `title_filters.include`: a job is kept if its title contains **at least one** of
  these words. Example: `FP&A`, `Financial Analyst`, `Finance Manager`.
- `title_filters.exclude`: a job is dropped if its title contains **any** of these.
  Example: `Intern`, `Director`, `Accounting`.
- `search.terms`: big job sites (Workday, Oracle, Eightfold) have a search box
  instead of a full list. These words are typed into it, one at a time.
- `experience.max_years_required`: drop jobs that ask for more years than this.
- `age.max_age_days`: drop jobs published more than this many days ago (0 = no limit).

Matching ignores upper and lower case and looks for whole words, so `Intern`
does not remove `International`.

## How to add a company

Add one line to `companies.yaml`. The values come from the company's job site address.

| System | How the job site address looks | Line to add |
|---|---|---|
| Greenhouse | `job-boards.greenhouse.io/acme` | `- {name: Acme, ats: greenhouse, board: acme}` |
| Lever | `jobs.lever.co/acme` | `- {name: Acme, ats: lever, board: acme}` |
| Ashby | `jobs.ashbyhq.com/acme` | `- {name: Acme, ats: ashby, board: acme}` |
| SmartRecruiters | `jobs.smartrecruiters.com/Acme` | `- {name: Acme, ats: smartrecruiters, board: Acme}` |
| Workday | `acme.wd5.myworkdayjobs.com/External` | `- {name: Acme, ats: workday, tenant: acme, wd: wd5, site: External}` |

Eightfold, Oracle and Jibe sites need a few more values. Copy an existing company
that uses the same system in `companies.yaml` and change the address.

If a company has no public job feed, add it anyway so it shows up in the report:

```yaml
- {name: Acme, ats: unsupported, note: "Own career site without a public job feed"}
```

Then test only that company (see below) to make sure it works.

## Run it on your computer

You need Python 3.12 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Test mode shows the results on screen and does not send email or change anything:

```powershell
.\.venv\Scripts\python.exe main.py --dry-run
.\.venv\Scripts\python.exe main.py --dry-run --only "Stripe,PayPal"
```

A full report is also saved to `reports/last_run.md`, and a preview of the email to
`reports/email_preview.html`.

## Email setup (Gmail)

The tool sends email through Gmail with an **App Password**, a 16 letter password
that Google creates for one program. It is not your normal password and you can
delete it at any time.

1. Turn on 2-Step Verification: <https://myaccount.google.com/security>
2. Create an App Password: <https://myaccount.google.com/apppasswords>
3. On your computer, copy `.env.example` to `.env` and fill in the three values.
   The `.env` file is listed in `.gitignore`, so it is never uploaded.
4. Send a test email (it does not mark jobs as sent):

```powershell
.\.venv\Scripts\python.exe main.py --send-test --only "Stripe"
```

## Run it every day on your computer

`run_daily.ps1` downloads the latest `seen_jobs.json` from GitHub, checks every
company, sends one email and uploads the updated `seen_jobs.json` back, so jobs are
never emailed twice. What happened in the last run is written to
`logs/last_daily_run.log`.

To schedule it every day at 7:00 am, run this once in PowerShell from the project
folder:

```powershell
$dir = (Get-Location).Path
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$dir\run_daily.ps1`"" -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -Daily -At 7:00am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "Job postings monitor" -Action $action -Trigger $trigger -Settings $settings
```

If the computer is off or asleep at 7:00 am, the task runs as soon as it is back on.
The time uses your computer's time zone.

The first run emails every matching job that is open today, so that email is big.
After that, each email only has the jobs published since the day before.

### Why not GitHub Actions?

The first version ran on GitHub Actions, but Workday career sites answer
"429 Too Many Requests" to GitHub's shared servers, so about half of the companies
could not be checked. The tool does not try to get around that, so the daily run
moved to a personal computer. The workflow in `.github/workflows/daily.yml` is kept
as a manual option (Actions tab > Daily job monitor > Run workflow), using three
repository secrets: `GMAIL_USER`, `GMAIL_APP_PASSWORD` and `EMAIL_TO`.

## Limitations

- Some companies (for example Google, Meta, Apple) have no public job feed, so they
  are reported as not supported.
- The daily run needs the computer to be turned on at some point during the day.
- Location and years of experience are read from the job text. When a job does not
  say, it is kept, so a few results may not fit perfectly.
- Job sites change from time to time. If a company starts showing an error in the
  report, its entry in `companies.yaml` may need an update.

## Credits

Written by the repository owner with the help of
[Claude](https://www.anthropic.com/claude) by Anthropic.
