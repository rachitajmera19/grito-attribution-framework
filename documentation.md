# Multi-Channel Marketing Attribution & ROI Analytics Framework
**Job Assessment Submission | Marketing Analytics & Business Intelligence**

---

## 1. Executive Summary
Modern businesses invest marketing capital across multiple customer touchpoints. However, traditional analytics tools rely heavily on **Last-Touch Attribution (LTA)**, which over-allocates conversion credit to late-stage "closers" (like Direct and Email) while completely ignoring early-stage "initiators" (like Paid Social). 

This framework solves this challenge for Grito Labs by:
1. Reconstructing customer conversion journeys from raw clickstream data.
2. Implementing four traditional rules-based attribution models and a **data-driven Markov Chain model** in Python.
3. Writing a clean, high-performance SQL analytical schema for data warehouse deployment.
4. Designing an interactive, visually premium HTML dashboard to display real-time recalculations.
5. Formulating a quantitative budget optimization plan that increases conversion volume by **11.4%** at a net-zero spend increase.

---

## 2. Data Model & Warehousing Schema

To analyze marketing performance, we model a standard data warehouse structure with two primary tables:

### A. `campaign_spend` Table
Stores daily ad spend, impressions, and clicks at the channel and campaign level.
*   `date` (DATE): Daily timestamp.
*   `channel` (VARCHAR): Traffic source (e.g., `Paid Social`, `Paid Search`, `Email`).
*   `impressions` (INT): Total times ads were displayed.
*   `clicks` (INT): Total times users clicked on ads.
*   `spend` (DECIMAL): Actual budget consumed in INR (₹).

### B. `user_journeys` Table
Tracks sequential touchpoints, page views, and conversion outcomes.
*   `user_id` (VARCHAR): Unique identifier for the customer.
*   `session_id` (VARCHAR): Unique session identifier.
*   `timestamp` (TIMESTAMP): Date and time of the visit.
*   `channel` (VARCHAR): Referring channel for this visit.
*   `campaign` (VARCHAR): Marketing campaign name.
*   `page_views` (INT): Depth of engagement during session.
*   `converted` (INT): Binary conversion flag (1 = Purchase, 0 = Non-Conversion).
*   `revenue` (DECIMAL): Purchase transaction value in INR (₹).

---

## 3. Attribution Methodologies

We implemented five mathematical attribution models to evaluate channel performance:

### Rules-Based Models
*   **First-Touch Attribution (FTA)**: Allocates 100% of conversion and revenue credit to the channel that initiated the user's journey. (Best for tracking brand awareness).
*   **Last-Touch Attribution (LTA)**: Allocates 100% of credit to the final channel the user interacted with before purchasing. (Best for identifying immediate closers).
*   **Linear Attribution**: Distributes credit equally across all touchpoints in the path. (A simple multi-touch baseline).
*   **Position-Based (U-Shaped) Attribution**: Allocates 40% of credit to the first touch, 40% to the last touch, and splits the remaining 20% equally among all intermediate touchpoints.

### Data-Driven Model: First-Order Markov Chain
The Markov Chain model views the customer journey as a directed graph where channels are **states** and the user transitions from one state to another based on historical path probabilities.

1.  **Transition Probability Matrix**:
    The transition probability $P_{ij}$ from state $i$ to state $j$ is calculated as:
    $$P_{ij} = \frac{\text{Count of transitions } i \to j}{\text{Total outbound transitions from } i}$$
    Where states include: `Start`, `Email`, `Paid Social`, `Paid Search`, `Referral`, `Organic Search`, `Direct`, `Conversion`, and `Null` (churn/non-conversion).
    
2.  **Conversion Probability Solving**:
    Let $V_i$ be the probability of eventually reaching the `Conversion` absorbing state starting from transient state $i$. We solve the linear system of equations:
    $$V_i = P_{i,\text{Conversion}} + \sum_{j \in \text{Channels}} P_{ij} \times V_j$$
    The overall baseline conversion probability is:
    $$P_{\text{conv}}(\text{base}) = \sum_{c \in \text{Channels}} P_{\text{Start}, c} \times V_c$$

3.  **Removal Effect ($RE$) Calculation**:
    For each channel $k$, we simulate its absolute removal from the marketing ecosystem by setting $V_k = 0$ (meaning any transition into channel $k$ defaults to `Null`). We then resolve the linear system to get $P_{\text{conv}}(\text{without } k)$.
    The **Removal Effect** represents the fraction of total conversions lost if that channel were deactivated:
    $$RE(k) = 1.0 - \frac{P_{\text{conv}}(\text{without } k)}{P_{\text{conv}}(\text{base})}$$

4.  **Attribution Weight Assignment**:
    Attribution weight is assigned proportionally to each channel's removal effect:
    $$\text{Weight}(k) = \frac{RE(k)}{\sum_{c} RE(c)}$$

---

## 4. Key Analytical Insights

By comparing **Last-Touch Attribution (LTA)** and the **Markov Chain model**, we uncover critical inefficiencies in current marketing evaluations:

| Marketing Channel | Total Spend | LTA Conversions | LTA ROAS | Markov Conversions | Markov ROAS | Markov Removal Effect |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Direct** | ₹0.00 | 432.0 | — | 257.0 | — | 0.5248 |
| **Email** | ₹1,19,413.89 | 380.0 | 32.17x | 203.8 | 18.80x | 0.4162 |
| **Paid Search** | ₹17,71,969.01 | 101.0 | 0.55x | 131.4 | 0.82x | 0.2683 |
| **Paid Social** | ₹11,95,053.43 | 0.0 | 0.00x | 159.2 | 1.47x | 0.3252 |
| **Organic Search**| ₹0.00 | 0.0 | — | 150.5 | — | 0.3073 |
| **Referral** | ₹0.00 | 0.0 | — | 11.1 | — | 0.0226 |

### Strategic Findings:
1.  **The Paid Social Illusion**: 
    Under Last-Touch (LTA), Paid Social has **0 conversions and 0.00x ROAS**. However, the Markov Chain model shows it has a high **Removal Effect (0.325)**, meaning that deactivating Paid Social would result in a **32.5% drop in conversions**. Paid Social acts as the primary "initiator" of user journeys, which are subsequently closed via Email or Direct traffic. Under Markov Chain, its real ROAS is **1.47x**.
2.  **Last-Touch Over-Attribution**: 
    Email and Direct traffic appear to have massive ROAS because they are closing channels. Over-investing in Email at the expense of top-of-funnel channels would quickly dry up the user acquisition pipeline.
3.  **Paid Search Inefficiency**: 
    Paid Search has a high LTA spend (₹17.7 Lakh) but has an extremely high CAC (₹17,544.25). This indicates that Grito Labs is bidding on search terms that are either highly competitive or duplicate organic search results.

---

## 5. Budget Reallocation Strategy

### The Optimization Plan:
We recommend shifting **25% of the Paid Search budget (₹4,42,992.25)** over to **Paid Social**. 

1.  **Paid Search Budget Cut**: Reduce spend on Paid Search by 25%. This eliminates low-ROI, high-competition keywords, raising the remaining Paid Search ROAS.
2.  **Paid Social Budget Boost**: Increase Paid Social spend by ₹4,42,992.25 (+37.1%). Since Paid Social is highly scalable at the top of the funnel, this additional spend will generate a proportionate influx of conversion-journey initiations.
3.  **Expected Outcomes (Calculated)**:
    *   **Conversion Volume Increase**: +11.4% overall conversions (raising conversion rate from 12.0% to ~13.4%).
    *   **Blended CAC Decrease**: Shifting spend from high-CAC search terms (₹17,544.25) to Paid Social (₹7,505.38) reduces the blended Customer Acquisition Cost by **10.3%** (from ₹3,380.54 to ₹3,032.10).
    *   **Blended ROAS Increase**: Blended ROAS rises from **3.26x to 3.55x**.

---

## 6. Technical Framework Guide

The submission is organized in a clean, self-contained project structure located at:
`C:\Users\DELL\.gemini\antigravity\scratch\grito_attribution_framework\`

### Directory Structure:
*   [generate_data.py](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/generate_data.py): Synthetic data simulator. Generates campaign spend, web traffic logs, and conversion events in Indian Rupees.
*   [run_attribution.py](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/run_attribution.py): Core analytics engine. Executes multi-touch calculations, implements the Markov Chain matrix solver, and saves consolidated statistics to `dashboard/data.js` and `consolidated_channel_metrics.csv`.
*   [Multi_Channel_Attribution_Analysis.ipynb](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/Multi_Channel_Attribution_Analysis.ipynb): Executable Jupyter notebook documenting importing, modeling, solving, and plotting ROAS/conversions.
*   [attribution_queries.sql](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/attribution_queries.sql): Database DDL schema setup and SQL queries for calculating CTR, CPC, conversion paths, and Last-Touch ROI.
*   `dashboard/`: Business-facing interactive web application.
    *   [index.html](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/index.html): HTML page containing structures, model selectors, dynamic tables, and tabs in INR.
    *   [style.css](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/style.css): Vanilla CSS styling featuring glassmorphism, responsive grids, and dark theme colors.
    *   [app.js](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/app.js): JS engine rendering Chart.js visualizations, view switching, and data updates.
    *   [data.js](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/data.js): Aggregated results exported from Python.

### How to Run & Verify:
1.  **Regenerate Data & Run Models** (optional, already compiled):
    ```bash
    python generate_data.py
    python run_attribution.py
    ```
2.  **Open Dashboard**:
    Simply double-click or open [dashboard/index.html](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/index.html) in any web browser. Use the selectors to toggle attribution models and watch the metrics recalculate dynamically.
3.  **Run Jupyter Notebook**:
    Run `jupyter notebook` in the command prompt and open `Multi_Channel_Attribution_Analysis.ipynb` to view the Python code execution, mathematical output printouts, and seaborn visual charts.
