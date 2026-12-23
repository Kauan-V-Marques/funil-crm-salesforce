CREATE OR REPLACE VIEW win_rate_by_source AS
SELECT LeadSource AS lead_source,
       count(*) FILTER (StageName = 'Closed Won') AS won,
       count(*) AS closed,
       won / closed AS win_rate,
       coalesce(sum(Amount) FILTER (StageName = 'Closed Won'), 0) AS won_amount
FROM Opportunity WHERE StageName IN ('Closed Won', 'Closed Lost')
GROUP BY 1 ORDER BY win_rate DESC, lead_source;

CREATE OR REPLACE VIEW owner_performance AS
SELECT OwnerName AS owner,
       count(*) FILTER (StageName = 'Closed Won') AS won,
       coalesce(sum(Amount) FILTER (StageName = 'Closed Won'), 0) AS won_amount,
       median(date_diff('day', CreatedDate, CloseDate))
           FILTER (StageName = 'Closed Won') AS median_cycle_days
FROM Opportunity GROUP BY 1 ORDER BY won_amount DESC, owner;

CREATE OR REPLACE VIEW pipeline AS
SELECT o.StageName AS stage_name, count(*) AS deals, sum(o.Amount) AS amount,
       sum(o.Amount * s.probability) AS weighted_amount
FROM Opportunity o JOIN stage s ON s.stage_name = o.StageName
WHERE o.StageName NOT IN ('Closed Won', 'Closed Lost')
GROUP BY 1, s.position ORDER BY s.position;
