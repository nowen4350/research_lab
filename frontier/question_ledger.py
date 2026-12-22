"""Local research questions, dependency edges and an append-only history."""

import hashlib
import json
import re
import sqlite3
import warnings
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_DB = HERE.parent / ".local" / "questions.sqlite3"
FIELDS = ("id", "track", "question", "reason", "next_step", "test", "kind", "priority", "minutes")
KINDS = ("collect", "check", "reason")
OBSERVATIONS = ("note", "lead", "supports", "challenges")


@contextmanager
def connect(path, *, create=False):
    path = Path(path).resolve()
    if create:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.exists() and not create:
        raise ValueError("No question notebook here. Run init first.")
    db = sqlite3.connect(
        path.as_uri() + ("?mode=rwc" if create else "?mode=rw"),
        uri=True,
        isolation_level=None,
        timeout=10,
    )
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        app = db.execute("PRAGMA application_id").fetchone()[0]
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if (app, version) != (1381190722, 1):
            if (
                not create
                or app
                or version
                or db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
            ):
                raise ValueError("This file is not a supported Research Lab notebook")
            db.executescript((HERE / "schema.sql").read_text())
        db.execute("PRAGMA journal_mode=WAL")
        if create:
            db.executescript((HERE / "paper-links.sql").read_text())
        yield db
    finally:
        db.close()


@contextmanager
def writing(db):
    """Serialize the eligibility check, state transition and history entry."""
    nested = db.in_transaction
    db.execute("SAVEPOINT batch" if nested else "BEGIN IMMEDIATE")
    try:
        yield
        db.execute("RELEASE batch" if nested else "COMMIT")
    except BaseException:
        if nested:
            db.execute("ROLLBACK TO batch")
            db.execute("RELEASE batch")
        else:
            db.rollback()
        raise


def item(db, key):
    row = db.execute("SELECT * FROM frontier WHERE id=?", (key,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown question {key!r}")
    return dict(row)


def log(db, key, author, kind, body, ref=None):
    db.execute(
        "INSERT INTO notes (question_id,author,kind,body,ref) VALUES (?,?,?,?,?)",
        (key, author, kind, body, ref),
    )


def add(db, entry, author, fingerprint=None):
    key = entry["id"]
    if not re.fullmatch(r"[a-z][a-z0-9.-]*", key):
        raise ValueError("Use a stable lowercase question ID with digits, dots or hyphens")
    db.execute(
        f"INSERT INTO questions ({','.join(FIELDS)},seed_hash) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (*[entry[k] for k in FIELDS], fingerprint),
    )
    log(db, key, author, "created", entry["question"])


def link(db, key, other, kind, author):
    if kind == "needs" and item(db, key)["status"] not in ("ready", "blocked"):
        raise ValueError("Only an unclaimed open question can gain a new prerequisite")
    item(db, other)
    left, right = sorted((key, other)) if kind == "related" else (key, other)
    db.execute("INSERT INTO edges VALUES (?,?,?)", (left, right, kind))
    log(db, key, author, kind, other)


def read_updates(path):
    findings = json.loads(path.read_bytes())
    if not isinstance(findings, list):
        raise ValueError(f"Expected a list in {path.name}")
    results = {}
    for row in findings:
        if (
            not isinstance(row, dict)
            or row.keys() != {"id", "body", "ref"}
            or not all(isinstance(v, str) and v.strip() for v in row.values())
            or row["id"] in results
        ):
            raise ValueError(f"Expected a distinct question, text and source in {path.name}")
        results[row["id"]] = row
    return results


def catalog(root=HERE):
    """Keep later results separate from the immutable definitions used by old notebooks."""
    entries = json.loads((root / "agenda.json").read_bytes())
    return entries, read_updates(root / "findings.json")


def fingerprint(entry):
    return hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()


def current_steps(root=HERE):
    progress = read_updates(root / "progress.json")
    entries, results = catalog(root)
    open_entries = {e["id"]: e for e in entries if "answer" not in e and e["id"] not in results}
    if not progress.keys() <= open_entries.keys():
        raise ValueError("Progress needs an open published question")
    return {fingerprint(open_entries[key]): update for key, update in progress.items()}


def present(rows, root=HERE):
    """Display current steps only for matching, ready questions. Never change a notebook."""
    ready = []
    for row in rows:
        code = row.pop("seed_hash")
        if code and row["status"] == "ready":
            ready.append((row, code))
    if not ready:
        return rows
    try:
        steps = current_steps(root)
    except (OSError, ValueError, TypeError, KeyError) as error:
        # Local writes may have committed before the CLI formats its reply.
        warnings.warn(
            f"Showing original steps because public progress is unavailable ({error})", stacklevel=2
        )
        return rows
    for row, code in ready:
        if (step := steps.get(code)) and row["id"] == step["id"]:
            row["original_step"] = row["next_step"]
            row["next_step"] = step["body"]
            row["progress_ref"] = step["ref"]
    return rows


def apply_findings(db, entries, results):
    questions = {e["id"]: e for e in entries if "answer" not in e}
    if not results.keys() <= questions.keys():
        raise ValueError("A finding must refer to a published question without an initial answer")
    # Transitive ancestor count gives an order with every prerequisite before its child.
    order = db.execute("""
        SELECT q.id FROM questions q LEFT JOIN dependencies d ON q.id=d.child
        GROUP BY q.id ORDER BY count(d.parent), q.id
    """).fetchall()
    for (key,) in order:
        if key not in results:
            continue
        entry = questions[key]
        result = results[key]
        body, ref = result["body"], result["ref"]
        if db.execute(
            """SELECT 1 FROM notes WHERE question_id=? AND ref=? AND
               (kind='resolved' OR (kind='supports' AND author='catalog' AND body=?))""",
            (key, ref, body),
        ).fetchone():
            continue
        # Every private edit appends history, including claims, reopening and new prerequisites.
        initial = 1 + sum(len(entry.get(k, [])) for k in ("sources", "needs", "related"))
        count = db.execute("SELECT count(*) FROM notes WHERE question_id=?", (key,)).fetchone()[0]
        if count == initial and item(db, key)["status"] == "ready":
            db.execute("UPDATE questions SET state='resolved' WHERE id=?", (key,))
            log(db, key, "catalog", "resolved", body, ref)
        else:
            log(db, key, "catalog", "supports", body, ref)


def seed(db, entries, results=None):
    """Load new catalog entries exactly once. A changed definition requires review."""
    if not entries or len({e["id"] for e in entries}) != len(entries):
        raise ValueError("The catalog must contain distinct questions")
    added = []
    with writing(db):
        for entry in entries:
            key = entry["id"]
            code = fingerprint(entry)
            existing = db.execute("SELECT seed_hash FROM questions WHERE id=?", (key,)).fetchone()
            if existing:
                if existing[0] != code:
                    raise ValueError(f"Different definition of {key}. Preserve the local notes.")
                continue
            add(db, entry, "catalog", code)
            added.append(entry)
        for entry in added:
            for kind in ("needs", "related"):
                for other in entry.get(kind, []):
                    link(db, entry["id"], other, kind, "catalog")
            for note in entry.get("sources", []):
                if note["kind"] not in OBSERVATIONS:
                    raise ValueError("Invalid evidence role")
                log(db, entry["id"], "catalog", note["kind"], note["body"], note["ref"])
        # Settle previously checked questions regardless of file order.
        for entry in added:
            if "answer" in entry:
                answer = entry["answer"]
                db.execute("UPDATE questions SET state='resolved' WHERE id=?", (entry["id"],))
                log(db, entry["id"], "catalog", "resolved", answer["body"], answer["ref"])
        if results:
            apply_findings(db, entries, results)
        if db.execute("SELECT 1 FROM frontier WHERE state='resolved' AND blocked_by>0").fetchone():
            raise ValueError("A completed question has an unresolved prerequisite")
    return len(added)


def queue(db, *, ready=True, kind=None, track=None, minutes=None, limit=None, goal=None):
    if limit is not None and limit < 1 or minutes is not None and minutes < 1:
        raise ValueError("Limit and available minutes must be positive")
    if goal is not None:
        item(db, goal)
    query = """
        SELECT id, status, kind, priority, minutes, track, question, next_step, seed_hash
        FROM frontier WHERE (? IS NULL OR status=?)
        AND (? IS NULL OR kind=?) AND (? IS NULL OR track=?)
        AND (? IS NULL OR minutes<=?)
        AND (? IS NULL OR id=? OR id IN (SELECT parent FROM dependencies WHERE child=?))
        ORDER BY priority DESC, minutes, id LIMIT ?
    """
    state = "ready" if ready else None
    args = (state, state, kind, kind, track, track, minutes, minutes, goal, goal, goal, limit or -1)
    return present([dict(row) for row in db.execute(query, args)])


def brief(db, key):
    (row,) = present([item(db, key)])
    if row["status"] != "claimed":
        row["holder"] = row["expires"] = None
    row["links"] = [
        dict(r)
        for r in db.execute(
            """
        SELECT CASE WHEN e.kind='related' THEN 'related'
                    WHEN e.child=? THEN 'needs' ELSE 'unlocks' END AS kind,
               f.id, f.status, f.question
        FROM edges e JOIN frontier f ON f.id=CASE WHEN e.child=? THEN e.parent ELSE e.child END
        WHERE e.child=? OR e.parent=? ORDER BY 1,2""",
            (key,) * 4,
        )
    ]
    row["history"] = [
        dict(r)
        for r in db.execute(
            "SELECT seq,time_utc,author,kind,body,ref FROM notes WHERE question_id=? ORDER BY seq",
            (key,),
        )
    ]
    return row


def transition(db, key, action, author, text=None, ref=None, lease=60):
    """A lease coordinates cooperating investigators. It grants no new permissions."""
    with writing(db):
        row = item(db, key)
        busy = row["status"] == "claimed"
        if busy and row["holder"] != author:
            raise ValueError(f"Claimed by {row['holder']}")
        if action == "claim":
            if row["status"] != "ready":
                raise ValueError(f"Cannot claim a {row['status']} question")
            if lease < 1:
                raise ValueError("A claim needs a positive time limit")
            db.execute(
                "UPDATE questions SET holder=?, expires=unixepoch()+? WHERE id=?",
                (author, lease * 60, key),
            )
            log(db, key, author, "claim", f"{lease} minutes")
            return
        if action == "release":
            if not busy:
                raise ValueError("No active claim to release")
            db.execute("UPDATE questions SET holder=NULL,expires=NULL WHERE id=?", (key,))
            log(db, key, author, action, "Released for another investigator")
            return
        if action == "reopen":
            if row["state"] == "open":
                raise ValueError("Already open")
            # A changed premise invalidates the completion of dependent checks.
            dependents = db.execute(
                """
                SELECT q.id, q.state FROM questions q JOIN dependencies d ON q.id=d.child
                WHERE d.parent=? AND (q.state='resolved' OR q.holder IS NOT NULL)
            """,
                (key,),
            ).fetchall()
            for other, state in dependents:
                db.execute(
                    "UPDATE questions SET state='open', holder=NULL, expires=NULL WHERE id=?",
                    (other,),
                )
                log(
                    db,
                    other,
                    author,
                    "reopened" if state == "resolved" else "release",
                    f"Recheck after {key} reopened",
                )
            state, event = "open", "reopened"
        elif action == "resolve" and row["status"] in ("ready", "claimed"):
            state = event = "resolved"
        elif action == "park" and row["state"] == "open":
            state = event = "parked"
        else:
            raise ValueError(f"Cannot {action} a {row['status']} question")
        db.execute(
            "UPDATE questions SET state=?, holder=NULL, expires=NULL WHERE id=?", (state, key)
        )
        log(db, key, author, event, text, ref)
