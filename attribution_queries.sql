-- =========================================================================
-- Grito Labs: Multi-Channel Marketing Attribution & ROI Analytics
-- SQL Queries & Data Warehouse Schemas
-- Author: Candidate (Data & Business Analytics)
-- =========================================================================

-- -------------------------------------------------------------------------
-- PART 1: Data Warehouse Schema DDL
-- -------------------------------------------------------------------------

-- Table: campaign_spend
-- Stores daily marketing spend, impressions, and clicks at the channel/campaign level
CREATE TABLE IF NOT EXISTS campaign_spend (
    date DATE,
    channel VARCHAR(50),
    impressions INT,
    clicks INT,
    spend DECIMAL(10, 2),
    PRIMARY KEY (date, channel)
);

-- Table: user_journeys
-- Stores raw web session logs, tracking page views, touchpoints, and conversion status
CREATE TABLE IF NOT EXISTS user_journeys (
    user_id VARCHAR(50),
    session_id VARCHAR(50) PRIMARY KEY,
    timestamp TIMESTAMP,
    channel VARCHAR(50),
    campaign VARCHAR(100),
    page_views INT,
    converted INT CHECK (converted IN (0, 1)),
    revenue DECIMAL(10, 2)
);


-- -------------------------------------------------------------------------
-- PART 2: Advanced Marketing Attribution SQL Queries
-- -------------------------------------------------------------------------

-- QUERY 1: Channel-Level Campaign Performance & Cost Metrics
-- Calculates Spend, Clicks, Impressions, CTR, and CPC for each channel.
SELECT 
    channel,
    SUM(spend) AS total_spend,
    SUM(impressions) AS total_impressions,
    SUM(clicks) AS total_clicks,
    -- Calculate Click-Through Rate (CTR)
    CASE 
        WHEN SUM(impressions) > 0 THEN ROUND(CAST(SUM(clicks) AS FLOAT) / SUM(impressions), 4)
        ELSE 0 
    END AS click_through_rate,
    -- Calculate Cost Per Click (CPC)
    CASE 
        WHEN SUM(clicks) > 0 THEN ROUND(SUM(spend) / SUM(clicks), 2)
        ELSE 0 
    END AS cost_per_click
FROM campaign_spend
GROUP BY channel
ORDER BY total_spend DESC;


-- QUERY 2: Reconstructing Customer Conversion Paths
-- Groups touchpoints for converting users chronologically to view the full journey path.
-- Uses string aggregation to compile the list of channels in sequence.
WITH ordered_touchpoints AS (
    SELECT 
        user_id,
        channel,
        timestamp,
        ROW_NUMBER() OVER(PARTITION BY user_id ORDER BY timestamp ASC) as touchpoint_rank
    FROM user_journeys
),
converting_users AS (
    SELECT DISTINCT user_id
    FROM user_journeys
    WHERE converted = 1
)
SELECT 
    t.user_id,
    -- Concatenates touchpoints in order. Note: GROUP_CONCAT is SQLite specific; 
    -- in PostgreSQL, STRING_AGG(channel, ' -> ' ORDER BY timestamp) is preferred.
    GROUP_CONCAT(t.channel, ' -> ') AS customer_journey_path,
    COUNT(t.channel) AS total_touchpoints
FROM ordered_touchpoints t
INNER JOIN converting_users c ON t.user_id = c.user_id
GROUP BY t.user_id
ORDER BY total_touchpoints DESC;


-- QUERY 3: First-Touch Attribution (FTA) Analysis
-- Allocates 100% of conversions and revenue to the initial touchpoint in the journey.
WITH converting_users AS (
    -- Get the total revenue and the timestamp details for converting users
    SELECT 
        user_id, 
        SUM(revenue) AS total_revenue
    FROM user_journeys
    WHERE user_id IN (SELECT DISTINCT user_id FROM user_journeys WHERE converted = 1)
    GROUP BY user_id
),
first_touchpoints AS (
    -- Identify the first channel touched by each user chronologically
    SELECT 
        user_id,
        channel AS first_channel,
        ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY timestamp ASC) AS row_num
    FROM user_journeys
)
SELECT 
    f.first_channel AS channel,
    COUNT(DISTINCT c.user_id) AS fta_conversions,
    SUM(c.total_revenue) AS fta_revenue
FROM converting_users c
INNER JOIN first_touchpoints f ON c.user_id = f.user_id
WHERE f.row_num = 1
GROUP BY f.first_channel
ORDER BY fta_revenue DESC;


-- QUERY 4: Last-Touch Attribution (LTA) Analysis
-- Allocates 100% of conversions and revenue to the final touchpoint in the journey.
WITH converting_users AS (
    SELECT 
        user_id, 
        SUM(revenue) AS total_revenue
    FROM user_journeys
    WHERE user_id IN (SELECT DISTINCT user_id FROM user_journeys WHERE converted = 1)
    GROUP BY user_id
),
last_touchpoints AS (
    -- Identify the last channel touched by each user chronologically
    SELECT 
        user_id,
        channel AS last_channel,
        ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY timestamp DESC) AS row_num
    FROM user_journeys
)
SELECT 
    l.last_channel AS channel,
    COUNT(DISTINCT c.user_id) AS lta_conversions,
    SUM(c.total_revenue) AS lta_revenue
FROM converting_users c
INNER JOIN last_touchpoints l ON c.user_id = l.user_id
WHERE l.row_num = 1
GROUP BY l.last_channel
ORDER BY lta_revenue DESC;


-- QUERY 5: End-to-End Last-Touch ROI & CAC Analytics Dashboard
-- Joins campaign spend with Last-Touch conversions to calculate ROAS and CAC.
WITH lta_summary AS (
    -- Re-compute LTA conversions and revenue in a CTE
    SELECT 
        l.channel,
        COUNT(DISTINCT c.user_id) AS conversions,
        SUM(c.total_revenue) AS revenue
    FROM (
        SELECT user_id, SUM(revenue) AS total_revenue
        FROM user_journeys
        GROUP BY user_id
        HAVING SUM(converted) > 0
    ) c
    INNER JOIN (
        SELECT user_id, channel, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY timestamp DESC) AS row_num
        FROM user_journeys
    ) l ON c.user_id = l.user_id
    WHERE l.row_num = 1
    GROUP BY l.channel
),
spend_summary AS (
    SELECT 
        channel,
        SUM(spend) AS total_spend
    FROM campaign_spend
    GROUP BY channel
)
SELECT 
    s.channel,
    COALESCE(s.total_spend, 0.0) AS ad_spend,
    COALESCE(l.conversions, 0) AS lta_conversions,
    COALESCE(l.revenue, 0.0) AS lta_revenue,
    
    -- Customer Acquisition Cost (CAC)
    CASE 
        WHEN COALESCE(l.conversions, 0) > 0 THEN ROUND(COALESCE(s.total_spend, 0.0) / l.conversions, 2)
        ELSE 0.0 
    END AS customer_acquisition_cost,
    
    -- Return on Ad Spend (ROAS)
    CASE 
        WHEN COALESCE(s.total_spend, 0.0) > 0 THEN ROUND(COALESCE(l.revenue, 0.0) / s.total_spend, 2)
        ELSE 0.0 
    END AS return_on_ad_spend
FROM spend_summary s
LEFT JOIN lta_summary l ON s.channel = l.channel
ORDER BY return_on_ad_spend DESC;
