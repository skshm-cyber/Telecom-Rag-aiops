"""Command-line demo: python -m aiops.cli [--count 5] [--single] [--seed 7]"""
import argparse

from .pipeline import Pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=5, help="alarms in burst")
    parser.add_argument("--single", action="store_true", help="single alert path")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    pipe = Pipeline()
    events, ticket = (pipe.run_single(args.seed) if args.single
                      else pipe.run_burst(args.count, args.seed))
    print("=== LIVE ALARMS ===")
    for e in events:
        print(f"{e.timestamp} [{e.severity}] {e.alarm_code} {e.alarm_name} @ {e.site_id}")
    print("\n=== AUTO-CREATED TICKET ===")
    for label, value in [
        ("Ticket", ticket.number), ("Title", ticket.title),
        ("Site ID", f"{ticket.site_id} ({ticket.region})"),
        ("Service CI", ticket.service_ci),
        ("Assignment group", ticket.assignment_group),
        ("Probable cause", ticket.probable_cause),
        ("First action", ticket.first_action),
        ("Escalation", ticket.escalation), ("Status", ticket.status),
    ]:
        print(f"{label}: {value}")
    print("Work log:")
    for line in ticket.work_log:
        print(f"  - {line}")
    print("\n[Engineer presses Assign]")
    ticket.assign()
    print(f"Status: {ticket.status}")


if __name__ == "__main__":
    main()
