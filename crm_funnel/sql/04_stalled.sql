-- Salesforce also adds a history row when the amount or close date changes, so rows that
-- repeat the previous stage are dropped: they must not restart the clock.
-- Dates have no time, so changes made on the same day are ordered by stage position.
CREATE OR REPLACE VIEW stage_stay AS
WITH history AS (
    SELECT h.OpportunityId AS opp_id, h.StageName AS stage_name, h.CreatedDate AS entered,
           coalesce(s.position, 99) AS position,
           lag(h.StageName) OVER (
               PARTITION BY h.OpportunityId ORDER BY h.CreatedDate, coalesce(s.position, 99)
           ) AS previous_stage
    FROM OpportunityHistory h LEFT JOIN stage s ON s.stage_name = h.StageName
)
SELECT opp_id, stage_name, entered,
       lead(entered) OVER (PARTITION BY opp_id ORDER BY entered, position) AS left_on
FROM history WHERE stage_name IS DISTINCT FROM previous_stage;

-- Open deals sitting in a stage for longer than 90% of the past stays in that stage.
CREATE OR REPLACE VIEW stalled AS
WITH usual AS (
    SELECT stage_name, quantile_cont(date_diff('day', entered, left_on), 0.9) AS p90_days
    FROM stage_stay WHERE left_on IS NOT NULL GROUP BY 1
)
SELECT o.Id AS opp_id, a.Name AS account, o.OwnerName AS owner, o.StageName AS stage_name,
       o.Amount AS amount, date_diff('day', st.entered, getvariable('today')) AS days_in_stage,
       u.p90_days
FROM Opportunity o
JOIN stage_stay st ON st.opp_id = o.Id AND st.left_on IS NULL
JOIN usual u ON u.stage_name = o.StageName
JOIN Account a ON a.Id = o.AccountId
WHERE o.StageName NOT IN ('Closed Won', 'Closed Lost') AND days_in_stage > u.p90_days
ORDER BY amount DESC;
