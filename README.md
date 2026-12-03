# 🌿 FoodWise – Smart Food Waste & Redistribution System

> **Track Smart. Waste Less. Share More.**

FoodWise is a modular Python Data Science and interactive web application designed for restaurants, college hostels, canteens, and catering facilities to track daily food preparation, consumption, and waste, estimate upcoming surplus, and redistribute safe surplus food to NGOs and community recipients before pickup deadlines expire.

---

## 1. Problem Statement

Institutional kitchens such as college hostel messes, canteens, and restaurants frequently prepare excess food due to fluctuating daily attendance and lack of structured tracking. Without daily quantitative logging:
- Kitchen managers cannot identify which food categories or menu items generate the highest avoidable waste.
- Safe, edible surplus food often spoils before nearby NGOs or community groups know it is available.
- Existing ad-hoc coordination lacks clear preparation timestamps, storage condition disclosures, allergen notes, and deadline enforcement.

---

## 2. Objectives

1. Provide a clean, intuitive interface for **Food Providers** to log daily preparation, consumption, and waste with automatic leftover calculation and strict input validation.
2. Enable **NGOs / Recipients** to discover, filter, and claim safe surplus food listings before pickup deadlines while preventing duplicate claims and expired pickups.
3. Persist all records reliably in a local **SQLite** database, keeping preloaded **Sample (Demo)** records strictly separated and labeled from **Real** operational records.
4. Apply **Pandas**, **NumPy**, and **Plotly** to compute genuine Key Performance Indicators (KPIs) and interactive visualizations.
5. Offer a transparent statistical baseline (**7-Day Simple Moving Average**) to estimate next-day surplus food when sufficient historical data exists.

---

## 3. Key Features

### Role-Based Experience
- **Food Provider:** Log/edit/delete daily food records, publish surplus food donations, mark claimed donations as completed, export CSVs, and analyze kitchen waste.
- **NGO / Recipient:** Search available donations by food name, location, and category; view preparation time, pickup deadline, storage condition, and allergen disclosures; claim available donations; and track claimed pickups.

### Food Waste Tracking Module (`pages/1_Food_Tracking.py`)
- Automatic calculation: `Leftover = Quantity Prepared − Quantity Consumed`.
- Input validation:
  - Quantities cannot be negative (`Prepared > 0`).
  - `Consumed <= Prepared`.
  - `Wasted <= Leftover`.
- Filter records by date range, category (`Rice`, `Vegetables`, `Bread`, `Dairy`, `Other`), food name, and dataset scope (`Real` vs `Sample (Demo)` vs `Combined`).
- Edit/delete existing logs and export filtered records as CSV.

### Food Donation Module (`pages/2_Food_Donations.py`)
- Required provider safety confirmation checkbox and a prominent **Food Safety & Allergen Responsibility Notice** clarifying that FoodWise does not guarantee food safety and providers remain responsible for safe handling and accurate allergen labeling.
- Automatic expiry synchronization using Python's `datetime`: listings past `pickup_deadline` automatically become `Expired` and cannot be claimed.
- Atomic SQLite claim update ensuring a claimed donation immediately disappears from available listings and cannot be double-claimed.

### Data Science & Analytics Dashboard (`pages/3_Analytics.py`)
- **6 Live KPIs:** Total Prepared, Total Consumed, Total Wasted, Total Donated (Claimed & Completed), Food Waste Percentage, and Donation Success Rate.
- **6 Interactive Plotly Charts:**
  1. Grouped bar chart of Prepared, Consumed, and Wasted food by category.
  2. Line chart of Daily Food Waste trends.
  3. Donut/Pie chart of Waste Distribution by category.
  4. Horizontal bar chart of Top Wasted Food items.
  5. Comparison chart of Donated vs. Available Surplus vs. Wasted food.
  6. Monthly Food Waste Comparison chart.
- **Simple Surplus Prediction (`prediction.py`):** 7-day Simple Moving Average baseline with an explicit `"How does this prediction work?"` explanation and graceful handling when fewer than 7 recorded days are available.

---

## 4. Technologies Used

| Component | Technology |
| :--- | :--- |
| Programming Language | Python 3.11+ |
| User Interface | Streamlit + Custom CSS (`assets/style.css`) |
| Data Processing | Pandas & NumPy |
| Interactive Visualizations | Plotly |
| Persistent Database | SQLite (`data/foodwise.db`) |
| Date & Time Logic | Python built-in `datetime` module |

---

## 5. Project Structure

```text
FoodWise/
├── app.py                      # Main landing page & overview dashboard
├── database.py                 # SQLite schema, CRUD, validation, expiry sync & demo data
├── analytics.py                # Pandas/NumPy KPI calculations & 6 Plotly charts
├── prediction.py               # 7-day Simple Moving Average surplus forecast
├── ui_utils.py                 # Shared sidebar role switcher, styling & safety notices
├── requirements.txt            # Python package dependencies
├── README.md                   # Project documentation
├── .streamlit/
│   └── config.toml             # Green/white/neutral theme configuration
├── assets/
│   └── style.css               # Custom dashboard CSS styling
├── data/
│   └── foodwise.db             # Auto-created SQLite database file
└── pages/
    ├── 1_Food_Tracking.py      # Food preparation & waste logging module
    ├── 2_Food_Donations.py     # Surplus donation publishing & NGO claiming module
    ├── 3_Analytics.py          # KPIs & 6 Plotly visualizations
    ├── 4_About.py              # About FoodWise & confirmation-gated demo data reset
    └── 5_Predictions.py        # Dedicated 7-day moving average surplus forecast page
```

---

## 6. Installation & Running the Application

1. **Navigate to the project directory:**
   ```bash
   cd FoodWise
   ```

2. **(Optional) Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Streamlit application:**
   ```bash
   python -m streamlit run app.py
   ```
   *(If `streamlit` is on your system PATH, `streamlit run app.py` also works.)*

---

## 7. Database Explanation

FoodWise automatically creates `data/foodwise.db` on startup using SQLite (`database.py`):

- **`food_records`**: Stores daily food tracking entries (`id`, `food_name`, `date`, `category`, `prepared_quantity`, `consumed_quantity`, `wasted_quantity`, `is_demo`, `created_at`). Leftover food is derived dynamically as `prepared_quantity - consumed_quantity`.
- **`donations`**: Stores surplus food listings (`id`, `food_name`, `quantity`, `category`, `provider_name`, `pickup_location`, `preparation_datetime`, `pickup_deadline`, `storage_condition`, `allergen_information`, `status`, `recipient_name`, `is_demo`, `created_at`, `claimed_at`).
- **`app_metadata`**: Tracks one-time initial sample seeding (`demo_seeded`) so user changes persist across restarts.

The `is_demo` flag (`1` = preloaded Sample/Demo, `0` = Real user entry) ensures demo figures are always clearly labeled and can be reset or cleared independently without affecting real data. Preloaded sample donations contain **no fake claims**.

---

## 8. Data Science Concepts Used

1. **Data Aggregation & Feature Derivation:** Grouping daily kitchen logs by date, category, food item, and month using Pandas `groupby` and computing `leftover_quantity = prepared - consumed`.
2. **Descriptive Ratios & KPIs:**
   - $\text{Food Waste Percentage} = \left(\frac{\text{Total Food Wasted}}{\text{Total Food Prepared}}\right) \times 100$
   - $\text{Donation Success Rate} = \left(\frac{\text{Claimed + Completed Listings}}{\text{Total Donation Listings}}\right) \times 100$
3. **Time-Series Smoothing (7-Day Simple Moving Average):** Computes the arithmetic mean and standard deviation (via NumPy) over the last 7 distinct recorded days' total leftover quantities as a transparent next-day baseline estimate.

---

## 9. Future Scope

- Multi-tenant authentication and verified NGO registration workflow.
- Automated email / SMS / WhatsApp pickup reminders before food deadlines.
- Menu-aware regression or seasonal forecasting (accounting for holidays, weekends, and exam weeks) once several months of real records are collected.
- Route optimization and map visualization for nearby NGO pickups.
