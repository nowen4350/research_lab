-- Add the directed paper graph without changing any question or note.
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS paper_links (
    question_id TEXT NOT NULL REFERENCES questions(id),
    source TEXT NOT NULL,
    relation TEXT NOT NULL CHECK (relation IN ('cites','first_read','lead','supported_by','challenged_by')),
    target TEXT NOT NULL CHECK (target <> source),
    snapshot TEXT,
    author TEXT,
    locator TEXT,
    reason TEXT,
    PRIMARY KEY (question_id,source,relation,target),
    CHECK (CASE WHEN relation = 'cites'
        THEN snapshot IS NOT NULL AND author IS NULL AND locator IS NULL AND reason IS NULL
        ELSE snapshot IS NULL AND author IS NOT NULL AND locator IS NOT NULL AND reason IS NOT NULL
    END)
) STRICT, WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS paper_outgoing ON paper_links(source,relation);
CREATE INDEX IF NOT EXISTS paper_incoming ON paper_links(target,relation);
CREATE UNIQUE INDEX IF NOT EXISTS first_paper ON paper_links(question_id,source)
WHERE relation='first_read';
COMMIT;
