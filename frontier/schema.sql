-- One local writer at a time. No article text, cloud credentials or scheduled jobs.
BEGIN IMMEDIATE;
PRAGMA application_id = 1381190722;
PRAGMA user_version = 1;

CREATE TABLE questions (
    id TEXT PRIMARY KEY,
    track TEXT NOT NULL CHECK (length(trim(track)) > 0),
    question TEXT NOT NULL CHECK (length(trim(question)) > 0),
    reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
    next_step TEXT NOT NULL CHECK (length(trim(next_step)) > 0),
    test TEXT NOT NULL CHECK (length(trim(test)) > 0),
    kind TEXT NOT NULL CHECK (kind IN ('collect', 'check', 'reason')),
    priority INTEGER NOT NULL CHECK (priority BETWEEN 1 AND 5),
    minutes INTEGER NOT NULL CHECK (minutes > 0),
    state TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'resolved', 'parked')),
    holder TEXT,
    expires INTEGER,
    seed_hash TEXT,
    CHECK ((holder IS NULL) = (expires IS NULL)),
    CHECK (holder IS NULL OR state = 'open')
) STRICT;

CREATE TABLE edges (
    child TEXT NOT NULL REFERENCES questions(id),
    parent TEXT NOT NULL REFERENCES questions(id),
    kind TEXT NOT NULL CHECK (kind IN ('needs', 'related')),
    PRIMARY KEY (child, parent, kind),
    CHECK (child <> parent)
) STRICT;
CREATE INDEX incoming ON edges(parent, kind);

-- UNION collapses multiple paths through a shared prerequisite.
CREATE VIEW dependencies AS
WITH RECURSIVE paths(child, parent) AS (
    SELECT child, parent FROM edges WHERE kind='needs'
    UNION
    SELECT p.child, e.parent FROM paths p JOIN edges e ON p.parent=e.child
    WHERE e.kind='needs'
)
SELECT * FROM paths;

CREATE TRIGGER acyclic BEFORE INSERT ON edges WHEN NEW.kind='needs'
BEGIN
    SELECT RAISE(ABORT, 'dependency cycle')
    WHERE EXISTS (SELECT 1 FROM dependencies
                  WHERE child=NEW.parent AND parent=NEW.child);
END;

CREATE TABLE notes (
    seq INTEGER PRIMARY KEY,
    question_id TEXT NOT NULL REFERENCES questions(id),
    time_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    author TEXT NOT NULL CHECK (length(trim(author)) > 0),
    kind TEXT NOT NULL CHECK (kind IN (
        'created','note','lead','supports','challenges','resolved','parked','reopened',
        'claim','release','needs','related'
    )),
    body TEXT NOT NULL CHECK (length(trim(body)) > 0),
    ref TEXT CHECK (ref IS NULL OR length(trim(ref)) > 0),
    CHECK (kind NOT IN ('lead','supports','challenges','resolved') OR ref IS NOT NULL)
) STRICT;
CREATE INDEX history ON notes(question_id, seq);
CREATE INDEX citations ON notes(ref) WHERE ref IS NOT NULL;

CREATE VIEW frontier AS
WITH blockers AS (
    SELECT child, count(*) AS blocked_by FROM dependencies
    JOIN questions ON id=parent WHERE state <> 'resolved' GROUP BY child
)
SELECT q.*,
       coalesce(blocked_by,0) AS blocked_by,
       CASE WHEN state <> 'open' THEN state
            WHEN blocked_by > 0 THEN 'blocked'
            WHEN expires > unixepoch() THEN 'claimed'
            ELSE 'ready' END AS status
FROM questions q LEFT JOIN blockers ON q.id=blockers.child;
COMMIT;
