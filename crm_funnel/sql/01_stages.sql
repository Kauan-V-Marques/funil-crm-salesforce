-- Default probabilities per stage, as configured in Salesforce's opportunity stages.
CREATE OR REPLACE TABLE stage AS
SELECT * FROM (VALUES
    ('Prospecting', 1, 0.10),
    ('Qualification', 2, 0.25),
    ('Proposal/Price Quote', 3, 0.50),
    ('Negotiation/Review', 4, 0.75),
    ('Closed Won', 5, 1.00),
    ('Closed Lost', NULL, 0.00)
) AS t (stage_name, position, probability);
