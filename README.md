# Grito Labs: Multi-Channel Marketing Attribution & ROI Analytics Suite
**Candidate Assessment Submission | Data & Business Analytics**

---

## 📌 Project Overview
This repository contains a comprehensive **Multi-Channel Marketing Analytics and Attribution Framework** designed for the Grito Labs assessment.

The project solves a major business challenge: evaluating the performance and return on ad spend (ROAS) of multi-channel customer journeys (`Paid Social`, `Paid Search`, `Email`, `Referral`, `Organic Search`, and `Direct`). 

By implementing traditional rules-based attribution models alongside a data-driven **first-order Markov Chain model**, this framework uncovers the hidden value of top-of-funnel channels (like Paid Social) that are completely invisible under traditional Last-Touch Attribution (LTA).

---

## 📁 Project Structure
The repository is organized as follows:
*   `dashboard/` — A visually stunning, interactive marketing analytics dashboard:
    *   [index.html](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/index.html) — HTML layout, navigation tabs, performance tables, and matrix heatmaps.
    *   [style.css](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/style.css) — Custom glassmorphic CSS styling, responsive layouts, and hover transitions.
    *   [app.js](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/app.js) — Tab switching, dynamic metric recalculation, Chart.js integrations, and probability color-interpolations.
    *   [data.js](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/data.js) — Dynamic JSON data export containing simulated and resolved statistics.
*   [Multi_Channel_Attribution_Analysis.ipynb](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/Multi_Channel_Attribution_Analysis.ipynb) — Fully commented Jupyter Notebook showing data loading, mathematical steps, Markov chain matrix solving, and matplotlib ROAS charts.
*   [attribution_queries.sql](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/attribution_queries.sql) — Production-ready SQL DDL schemas and advanced analytical queries (CTEs, Window functions like `ROW_NUMBER()`, string aggregation).
*   [generate_data.py](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/generate_data.py) — Python script simulating customer journey logs (12,270 touchpoints) and spend profiles in Indian Rupees (₹).
*   [run_attribution.py](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/run_attribution.py) — Core Python engine implementing first/last touch, linear, position-based, and Markov Chain models (calculating transition matrices and removal effects).
*   [create_notebook.py](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/create_notebook.py) — Programmatic notebook builder.
*   [documentation.md](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/documentation.md) — Comprehensive technical report detailing variables, assumptions, mathematical formulas, insights, and a quantitative budget reallocation strategy.

---

## 📈 Strategic Insights in Rupees (₹)
*   **The Last-Touch Illusion**: Paid Social spend of **₹11,95,053.43** results in **₹0 revenue and 0 conversions** under Last-Touch Attribution (LTA) because it is a top-of-funnel initiator.
*   **The Data-Driven Reality**: Our **Markov Chain Solver** shows that Paid Social has a high **Removal Effect of 0.325**, driving **₹17,53,958.00 in revenue (1.47x ROAS)**. Without it, overall conversions would collapse by **32.5%**.
*   **Search keyword waste**: Paid Search has a high CAC (**₹17,544.25**) and low ROAS (**0.55x**), indicating Grito Labs is bidding on overlapping or low-intent keywords.
*   **Optimized Strategy**: Shifting **25% of Paid Search budget (₹4,42,992.25)** to Paid Social increases conversion volume by **11.4%** at net-zero budget change, raising blended ROAS from **3.26x to 3.55x**.

---

## 🚀 How to Run and Verify
1.  **Ingest Data & Solve Models**:
    Run the Python pipeline (already pre-compiled for convenience):
    ```bash
    python generate_data.py
    python run_attribution.py
    ```
2.  **Jupyter Notebook**:
    Ensure you have `pandas`, `numpy`, `matplotlib`, and `seaborn` installed:
    ```bash
    pip install pandas numpy matplotlib seaborn
    ```
    Launch the Jupyter environment:
    ```bash
    jupyter notebook
    ```
    Open [Multi_Channel_Attribution_Analysis.ipynb](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/Multi_Channel_Attribution_Analysis.ipynb) and execute the cells.
3.  **View Interactive Dashboard**:
    Open [dashboard/index.html](file:///C:/Users/DELL/.gemini/antigravity/scratch/grito_attribution_framework/dashboard/index.html) in any web browser. Use the sidebar menu to view **Overview**, **Transition Matrix**, and **Strategic Insights** tabs. Use the model selectors to recalculate KPIs dynamically.
