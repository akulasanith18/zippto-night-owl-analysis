# zippto-night-owl-analysis
End-to-end unit economics, data cleaning, and A/B test analysis for Zippto Night Owl (00:00–04:00 IST) across 316,981 delivered orders. Includes fixed-cost margin modeling, city-level insights, a live Streamlit dashboard, and a 1-page CFO memo.
---
###Description: Zippto Night Owl Analysis

**Project Overview**

An end-to-end profitability, data quality, and A/B test analysis for **Zippto Night Owl** (a 10-minute grocery app's midnight-to-4:00 AM IST delivery service across Bengaluru, Mumbai, Gurugram, and Hyderabad). Covering 16 weeks of data (~340,249 raw order rows) since launch on **28 September 2026**, the project answers whether late-night orders are making or losing money and gives a clear, data-backed recommendation to the CFO.

**1. Data Cleaning & Quality Audit (`solve.py`)**

Before running any calculations, we built a Python pipeline (`pandas`, `numpy`) to catch and fix five real-world data issues:

* **Timezone Normalization (Q11):** Identified and converted **102,224** raw UTC timestamps (ending in `Z`) into `Asia/Kolkata` (IST) so midnight-to-4 AM orders were classified accurately.
* **Deduplication (Q10):** Removed **3,702** duplicate `order_id` rows.
* **Test Order Removal:** Filtered out **900** internal test orders (`is_test = True`).
* **City Alias Standardization:** Merged inconsistent casing and aliases (`Bangalore`/`BLR`/`bengaluru`, `Bombay`/`mumbai`, `Gurgaon`/`gurugram`, `Hyd`/`hyderabad`) into 4 clean canonical cities.
* **Refund Sign Correction:** Fixed negative `gmv` values on `REFUNDED` rows using `abs()` before subtracting refunds from gross GMV.
* **Result:** **316,981** cleaned, delivered orders across all 16 weeks (Q1).

**2. Unit Economics & 12 Business Questions**

Using the `cost_sheet.json` formula (`Net Revenue = 22% × (GMV - discount) + delivery fee`, `Packaging = ₹7/order`, `Night Store Cost = ₹2,300/store/night` across 16 night-enabled stores × 57 nights including 0-order nights), we answered all 12 business questions:

* **Order Share & Operations:** Night orders represent **16.89%** of orders since launch, with a **lower AOV** (**₹475.08** vs. **₹575.30** day), **better on-time delivery** (**80.31%** vs. **66.58%** day), and a **strong 85.72% repeat rate** (`7,687 / 8,968` customers).
* **Profitability Verdict:** Night orders are **positive before fixed store costs (+₹48.71 CM/order)**, but the **₹20,97,600** fixed night store cost flips overall Night CM to **−₹22.78/order** (vs. **+₹97.17/order** day).
* **City Breakdown:** **Hyderabad (−₹53.96/order)** and **Gurugram (−₹52.41/order)** burn the most cash due to lower order volume against the same ₹5,24,400 fixed store cost each, while **Mumbai (−₹10.43/order)** and **Bengaluru (−₹2.68/order)** are near breakeven.
* **Refund Leakage:** Night refund rate (**3.85%**) is **2.3× higher** than daytime (**1.69%**).
* **A/B Test (Free Delivery vs. Control):** Waiving delivery fees drove a **+14.85% lift** in night orders per assigned user (`0.7467` vs. `0.6501`).

**3. Deliverables Built & Deployed**

* **GitHub Repository (`akulasanith18/zippto-night-owl-analysis`):** Public repo containing `solve.py` (full cleaning & analysis script), `app.py` (dashboard code), `requirements.txt`, and `README.md`.
* **Interactive Live Dashboard (Streamlit Community Cloud):** Deployed publicly at `[https://zippto-night-owl-analysis-sanithakula.streamlit.app/](https://zippto-night-owl-analysis-sanithakula.streamlit.app/)` with **City** and **Day Part** filters, 5 top-level KPIs, 4 interactive Plotly charts (Net GMV by city, Night CM/order by city, Day vs. Night comparison, and A/B test lift), and an expandable data-cleaning audit.
* **Executive Report & 1-Page CFO Memo (Google Docs / PDF):** Public document containing the full data-cleaning summary, the 12-question answer table with matching Python logic, and a 1-page CFO memo recommending dark-store consolidation in Hyderabad and Gurugram, a **₹499+ minimum order value** for free delivery in Bengaluru and Mumbai, and a refund audit to close the 3.85% vs. 1.69% gap.
