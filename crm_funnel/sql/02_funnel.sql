-- Furthest stage each opportunity ever reached. A lost deal keeps the stage it
-- died in, and a skipped stage counts as passed.
CREATE OR REPLACE VIEW reached AS
SELECT h.OpportunityId AS opp_id, max(s.position) AS furthest
FROM OpportunityHistory h JOIN stage s ON s.stage_name = h.StageName
GROUP BY 1;

-- Open deals have not had the chance to advance yet, so conversion only uses closed ones.
CREATE OR REPLACE VIEW funnel AS
WITH closed AS (
    SELECT r.furthest FROM reached r JOIN Opportunity o ON o.Id = r.opp_id
    WHERE o.StageName IN ('Closed Won', 'Closed Lost')
),
counts AS (
    SELECT s.position, s.stage_name, count(c.furthest) AS deals
    FROM stage s LEFT JOIN closed c ON c.furthest >= s.position
    WHERE s.position IS NOT NULL
    GROUP BY 1, 2
)
SELECT position, stage_name, deals,
       deals / nullif(lag(deals) OVER (ORDER BY position), 0) AS step_conversion,
       deals / nullif(first_value(deals) OVER (ORDER BY position), 0) AS total_conversion
FROM counts ORDER BY position;
