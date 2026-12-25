-- One private, immutable snapshot. No source bodies or token vectors.
PRAGMA user_version = 1;

CREATE TABLE snapshot (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    catalog TEXT NOT NULL,
    decisions TEXT NOT NULL,
    edition TEXT NOT NULL,
    tokenizer TEXT NOT NULL,
    vocab INTEGER NOT NULL,
    seed TEXT NOT NULL
);

CREATE TABLE sources (
    id TEXT PRIMARY KEY NOT NULL,
    sha256 TEXT NOT NULL,
    owner TEXT NOT NULL,
    origin TEXT NOT NULL,
    revision TEXT NOT NULL,
    path TEXT NOT NULL UNIQUE,
    language TEXT NOT NULL,
    kind TEXT NOT NULL,
    license TEXT NOT NULL,
    credit TEXT NOT NULL,
    split TEXT NOT NULL CHECK (split IN ('train','validation','test')),
    bytes INTEGER NOT NULL CHECK (bytes >= 0),
    tokens INTEGER NOT NULL CHECK (tokens >= 0),
    token_sha256 TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN
        ('candidate','whole','exercise_only','both','held','withdrawn','protected')),
    CHECK (split = 'train' OR state IN ('protected','withdrawn'))
);
CREATE INDEX source_aliases ON sources(sha256);
CREATE INDEX owner_history ON sources(owner, split);
CREATE INDEX source_scope ON sources(language, kind, state, tokens);

-- Only requests allowed by the supplied decisions get a row here.
CREATE TABLE candidates (
    id TEXT PRIMARY KEY NOT NULL,
    parent TEXT NOT NULL REFERENCES sources(id),
    kind TEXT NOT NULL CHECK (kind IN ('ordinary','edit','stop')),
    role TEXT NOT NULL,
    lo INTEGER, a INTEGER, z INTEGER, hi INTEGER,
    length INTEGER NOT NULL CHECK (length > 1),
    targets INTEGER NOT NULL CHECK (targets > 0),
    answer_labels INTEGER NOT NULL CHECK (answer_labels BETWEEN 0 AND targets),
    priority TEXT NOT NULL,
    CHECK ((kind = 'ordinary' AND lo IS NULL AND a IS NULL AND z IS NULL AND hi IS NULL
            AND targets = length - 1 AND answer_labels = 0)
        OR (kind IN ('edit','stop') AND lo IS NOT NULL AND a IS NOT NULL AND z IS NOT NULL
            AND hi IS NOT NULL AND 0 <= lo AND lo < a AND a <= z AND z < hi
            AND targets = length - 3 AND answer_labels >= 1
            AND (a = z) = (kind = 'stop') AND (answer_labels = 1) = (kind = 'stop')))
);
CREATE UNIQUE INDEX one_file ON candidates(parent) WHERE kind = 'ordinary';
CREATE UNIQUE INDEX one_window ON candidates(parent, lo, a, z, hi) WHERE kind <> 'ordinary';
CREATE INDEX by_parent ON candidates(parent, length);
CREATE INDEX by_length ON candidates(length);
CREATE INDEX draw_order ON candidates(priority, id);

CREATE VIEW inventory AS
    SELECT language, kind, state, count(*) AS observations, sum(tokens) AS source_tokens
    FROM sources GROUP BY language, kind, state;
CREATE VIEW capacity AS
    SELECT s.language, s.kind AS source_kind, c.kind AS row_kind, count(*) AS requests,
           sum(c.targets) AS targets, sum(c.answer_labels) AS answer_labels
    FROM candidates c JOIN sources s ON s.id = c.parent
    GROUP BY s.language, s.kind, c.kind;
