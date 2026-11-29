"""Entry point.

  python main.py --dry-run                 test mode: show results, send nothing, remember nothing
  python main.py --dry-run --only Stripe   test just one or a few companies (comma separated)
  python main.py --send-test --only Stripe send a test email, remember nothing
  python main.py                           real run: email new jobs and remember them
"""

import argparse
import sys

from monitor.config import ROOT, load_companies, load_settings
from monitor.pipeline import run
from monitor.report import jobs_listing, save_report, summary_table
from monitor.storage import load_seen, save_seen


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Daily finance job monitor")
    parser.add_argument("--dry-run", action="store_true",
                        help="Test mode: show results, do not send email or update seen_jobs.json")
    parser.add_argument("--ignore-seen", action="store_true",
                        help="Treat every job as new (useful for testing)")
    parser.add_argument("--send-test", action="store_true",
                        help="Send the email but do not update seen_jobs.json (to check the Gmail setup)")
    parser.add_argument("--only", default="",
                        help="Comma separated company names to check, e.g. 'Stripe,PayPal'")
    args = parser.parse_args()

    settings = load_settings()
    companies = load_companies()
    if args.only:
        wanted = {n.strip().lower() for n in args.only.split(",")}
        companies = [c for c in companies if c["name"].lower() in wanted]
    seen = {} if args.ignore_seen else load_seen()

    print(f"Mode: {'TEST (dry run)' if args.dry_run else 'REAL'} | companies: {len(companies)}\n")
    results = run(companies, settings, seen)
    new_jobs = [j for r in results for j in r.new_jobs]

    print("\n" + summary_table(results))
    print("\n# New jobs" + (jobs_listing(results) or "\n(none)"))
    print(f"\nTotal new jobs: {len(new_jobs)}  |  report saved to {save_report(results)}")

    from monitor.emailer import send_email, build_html
    preview = ROOT / "reports" / "email_preview.html"
    preview.write_text(build_html(results), encoding="utf-8")
    print(f"Email preview saved to {preview}")

    if args.dry_run:
        print("Test mode: no email sent, seen_jobs.json not changed.")
        return
    if args.send_test:
        if new_jobs:
            send_email(results)
            print("Test email sent. seen_jobs.json not changed.")
        else:
            print("Nothing new to put in a test email.")
        return
    if new_jobs:
        send_email(results)
        print("Email sent.")
    else:
        print("Nothing new: no email sent.")
    save_seen(load_seen(), [j.key for j in new_jobs])


if __name__ == "__main__":
    main()
