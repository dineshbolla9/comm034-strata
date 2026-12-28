CREATE TABLE observations(
    id VARCHAR PRIMARY KEY, label VARCHAR, captured VARCHAR, bytes INTEGER,
    words INTEGER, sentences INTEGER, mean_length DOUBLE, median_length DOUBLE, deviation DOUBLE
);
CREATE TABLE vocabulary(
    note VARCHAR, kind VARCHAR, term VARCHAR, hits INTEGER,
    PRIMARY KEY(note, kind, term)
);
CREATE TABLE sizes(note VARCHAR, length INTEGER, hits INTEGER, PRIMARY KEY(note,length));
CREATE TABLE refreshes(ordinal INTEGER, mode VARCHAR, finished VARCHAR, imported INTEGER, total INTEGER);
