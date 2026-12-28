-- totals
SELECT count(*) AS notes, coalesce(sum(words),0) AS words,
       coalesce(sum(sentences),0) AS sentences,
       round(sum(words)/nullif(sum(sentences),0),2) AS mean
FROM observations;
-- terms
SELECT term, sum(hits) AS uses, count(*) AS sites
FROM vocabulary WHERE kind='terms' GROUP BY term
ORDER BY uses DESC, term LIMIT 12;
-- starts
SELECT term, sum(hits) AS uses, count(*) AS sites
FROM vocabulary WHERE kind='starts' GROUP BY term
ORDER BY uses DESC, term LIMIT 10;
-- breadth
SELECT term, count(*) AS sites, sum(hits) AS uses
FROM vocabulary WHERE kind='terms' GROUP BY term HAVING count(*)>1
ORDER BY sites DESC, uses DESC, term LIMIT 10;
-- lengths
SELECT length, sum(hits) AS uses FROM sizes
GROUP BY length ORDER BY length;
-- history
SELECT * FROM refreshes ORDER BY ordinal DESC LIMIT 8;
