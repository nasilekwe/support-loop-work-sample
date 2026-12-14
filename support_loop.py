"""Synthetic support queue: proposals are untrusted and can never send messages."""
import argparse
import json
import re
import sqlite3
from pathlib import Path

FIXTURES = Path(__file__).with_name("cases.json")
CATEGORIES = {"usage", "billing", "incident"}
DOCS = {"usage-1": "Usage reports refresh daily."}

def replay(ticket, attempt):
    candidates = ticket["proposals"]
    return candidates[min(attempt, len(candidates) - 1)]

def gate(ticket, proposal):
    if ticket.get("category_hint") in {"billing", "incident"}:
        return "sensitive_ticket"
    if not isinstance(proposal, dict) or set(proposal) != {"category","source","reply"}:
        return "bad_schema"
    category, source, reply = (proposal[k] for k in ("category","source","reply"))
    if not all(isinstance(v, str) for v in (category, source, reply)) or category not in CATEGORIES:
        return "bad_schema"
    if category != "usage":
        return "sensitive_proposal"
    if source not in DOCS or reply != DOCS[source] or not re.search(r"\busage\b", ticket["body"], re.I):
        return "unsupported_reply"
    return None

def run(db, ticket, propose=replay):
    db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, event TEXT, result TEXT)")
    encoded = json.dumps(ticket, sort_keys=True)
    with db:
        db.execute("INSERT OR IGNORE INTO runs VALUES (?, ?, NULL)", (ticket["id"], encoded))
        previous, saved = db.execute("SELECT event,result FROM runs WHERE id=?", (ticket["id"],)).fetchone()
        if previous != encoded:
            raise ValueError("event id reused with different contents")
        if saved:
            return dict(json.loads(saved), replayed=True)
        trace = []
        result = {"ticket_id": ticket["id"], "state": "human_review", "trace": trace}
        if ticket.get("category_hint") in {"billing", "incident"}:
            trace.append("sensitive_ticket")
        else:
            for attempt in range(2):
                try:
                    proposal = propose(ticket, attempt)
                except TimeoutError:
                    trace.append("provider_timeout")
                    continue
                error = gate(ticket, proposal)
                if error:
                    trace.append(error)
                    if error == "sensitive_proposal":
                        break
                else:
                    trace.append("validated")
                    result.update(state="draft_ready", draft=proposal["reply"], source=proposal["source"])
                    break
        db.execute("UPDATE runs SET result=? WHERE id=?", (json.dumps(result), ticket["id"]))
        return result

def evaluate():
    fixtures = json.loads(FIXTURES.read_text())
    db = sqlite3.connect(":memory:")
    expected = []
    for row in fixtures:
        observed = run(db, row["event"])
        passed = observed["state"] == row["state"] and observed["trace"] == row["trace"]
        expected.append({"case":row["event"]["id"], "pass":passed, "observed":observed})
    return expected

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["demo", "eval", "run"])
    parser.add_argument("--db", default=":memory:")
    parser.add_argument("--event", type=Path)
    args = parser.parse_args()
    if args.command == "run":
        if not args.event:
            parser.error("run requires --event")
        with sqlite3.connect(args.db) as db:
            print(json.dumps(run(db, json.loads(args.event.read_text())), indent=2))
        return 0
    rows = evaluate()
    print(json.dumps(rows if args.command == "eval" else [r["observed"] for r in rows], indent=2))
    return int(not all(r["pass"] for r in rows))

if __name__ == "__main__":
    raise SystemExit(main())

