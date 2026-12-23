-- Open deals sitting in a stage for longer than 90% of the past stays in that stage.
CREATE OR REPLACE VIEW stage_stay AS
SELECT OpportunityId AS opp_id, StageName AS stage_name, CreatedDate AS entered,
       lead(CreatedDate) OVER (PARTITION BY OpportunityId ORDER BY CreatedDate) AS left_on
FROM OpportunityHistory;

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
