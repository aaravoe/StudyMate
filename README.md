# Personal Budget Analyser — Full-Stack Web Application

A modern, responsive, and professional full-stack financial dashboard built upon the foundation of the Python CLI application `budget_analyser.py`.

The web application transforms command-line budgeting into an interactive experience inspired by the architectural minimalism and luxury design principles of **The Star Singapore** ([thestar.sg](https://www.thestar.sg/)), while preserving the mathematical formulas, categorization logic, budget threshold warnings, and automated financial insights of the original Python code.

---

## 🌟 Visual Design Inspiration & Palette

The design strictly follows the defined dark luxury aesthetic:

```css
:root {
    --text: #f5fbf3;
    --background: #040803;
    --primary: #4eba3b;
    --secondary: #222a68;
    --accent: #693097;
}
```

- **Architectural Dark Interface**: Deep obsidian surface (`#040803`) with subtle ambient light reflections and glowing borders.
- **Primary Highlights**: Vivid financial emerald green (`#4eba3b`) indicating positive earnings, cash flow, and primary call-to-actions.
- **Accents & Visual Depth**: Midnight blue (`#222a68`) and royal amethyst (`#693097`) differentiating discretionary categories and financial analytics.
- **High-Density Typography**: Sans-serif headings paired with crisp body font and monospace numeral alignments for currency display.

---

## 🔒 Python Logic Preservation Guarantee

In strict compliance with the project requirements:
1. **Zero Modifications to Business Formulas**: `budget_analyser.py` remains completely intact and functional both as a standalone console utility and as the core financial engine for the web app.
2. **Adapter Architecture**: The `services/budget_service.py` layer connects Flask to `budget_analyser.py`, syncing user transaction and budget state into `budget_analyser.data` and delegating calculations directly to:
   - `budget_analyser.filter_transactions()`
   - `budget_analyser.sum_by_type()`
   - `budget_analyser.sum_by_category()`
   - `budget_analyser.sum_by_group()`
   - `budget_analyser.generate_tips()`
   - `budget_analyser.money()` and `budget_analyser.bar()`
3. **No Duplicate JavaScript Calculations**: Chart.js and dashboard elements render values computed and formatted by Python.

---

## 🚀 Key Features

### 1. Secure Authentication & Multi-User Isolation
- Session-based authentication with secure password hashing (`generate_password_hash`, `check_password_hash`).
- User records persisted in `data/users.csv`.
- Each user's transactions and budgets are tagged with a unique `user_id`, completely isolating data between accounts.

### 2. Dashboard
- Real-time welcome greeting and current period status.
- 4 Key Stat Cards: Total Income, Total Expenses, Available Balance, and Savings Rate.
- Cash Flow Dynamics Chart (Income vs Expense vs Balance).
- Category Expense Breakdown (Doughnut Chart).
- Needs vs Wants Comparison (Doughnut Chart + Metric Cards).
- Recent Transactions Table with quick delete actions.
- Active Budgets Status Overview with real-time percentage utilisation.
- Automated Financial Insights box (`generate_tips`).

### 3. Transaction Management
- Ledger table with date, transaction type badge (+ Income / - Expense), category, notes, and formatted currency amounts.
- Filter by month (`YYYY-MM` or All Time).
- Filter by type (`Income Only`, `Expense Only`, `All Types`).
- Real-time keyword search across notes and categories.
- Single-click transaction deletion with modal confirmation.

### 4. Income & Expense Entry
- Modal accessible from every screen via the `+ Add Transaction` button.
- Support for default income sources (`Salary`, `Pocket Money`, `Freelance`, `Gift`, `Other`) and expense categories (`Rent`, `Groceries`, `Utilities`, `Transport`, `Health`, `Education`, `Dining Out`, `Entertainment`, `Shopping`, `Travel`, `Other`).
- Dynamic custom category and source input.
- Automatic budget threshold warning: alerts user if expense crosses 80% utilisation or exceeds monthly budget.

### 5. Monthly Budget Management
- Set category budgets with monthly limits.
- Category budget cards featuring:
  - Spent amount vs Limit amount.
  - Remaining amount (or over-budget excess).
  - Utilization percentage progress bar (green `<80%`, warning amber `80%-100%`, danger red `>100%`).
  - ASCII representation bar from `budget_analyser.bar()`.
  - Remove/edit budget options.

### 6. Deep Financial Analysis
- Period filtering (All Time or specific month).
- 50/30/20 Rule Check with status badges (`OK`, `High`, `Low`):
  - **Needs**: Target ≤ 50%
  - **Wants**: Target ≤ 30%
  - **Savings**: Target ≥ 20%
- Ranked category spending table sorted from highest to lowest expenditure.
- Monthly financial trends table and interactive multi-month bar/line trajectory chart.
- Algorithmic financial tips based on spending-to-income ratios.

### 7. CSV Data Management
- Persistent storage in `data/transactions.csv` and `data/budgets.csv`.
- Download transactions as CSV.
- Download category budgets as CSV.
- Upload and import CSV files with validation (supports `Append` and `Replace` modes).
- Duplicate transaction prevention and malformed row error reporting.
- Live data preview table of stored records.

---

## 📁 Project Directory Structure

```text
milestoen manas/
│
├── app.py                     # Flask application routes, auth & API endpoints
├── budget_analyser.py         # Original, unmodified Python budget engine
├── requirements.txt           # Python dependency specifications
├── README.md                  # Comprehensive documentation
├── .gitignore                 # Git ignore rules
│
├── data/                      # Persistent CSV storage directory
│   ├── users.csv              # User credentials & account metadata
│   ├── transactions.csv       # User transaction records
│   └── budgets.csv            # Category budget limits
│
├── services/                  # Business logic adapter layer
│   ├── __init__.py
│   ├── budget_service.py      # Adapter interfacing with budget_analyser.py
│   └── csv_service.py         # Thread-safe atomic CSV persistence
│
├── templates/                 # Jinja2 HTML templates
│   ├── base.html              # Shared navigation, modals, and layout
│   ├── login.html             # User login interface
│   ├── register.html          # User registration interface
│   ├── dashboard.html         # Main dashboard interface
│   ├── transactions.html      # Transaction ledger and filters
│   ├── budgets.html           # Monthly category budget management
│   ├── analysis.html          # 50/30/20 rule and trend analysis
│   ├── csv_data.html          # CSV import, export, and preview
│   ├── 404.html               # Not found error page
│   └── 500.html               # Server error page
│
├── static/                    # Frontend assets
│   ├── css/
│   │   └── style.css          # Design system & responsive styles
│   └── js/
│       └── app.js             # Modals, form interactions, and Chart.js engine
│
└── tests/                     # Automated test suite
    └── test_app.py            # Unit and integration tests
```

---

## 🛠️ Installation & Execution

### Prerequisites
- Python 3.8+ (tested on Python 3.14)
- pip

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch the Web Application
```bash
python app.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

### 3. Run the Original Console Application
The original CLI tool remains fully functional:
```bash
python budget_analyser.py
```

---

## 🧪 Running Automated Tests

Run the complete test suite verifying Python calculations, CSV atomic persistence, user isolation, threshold alerts, and HTTP endpoints:

```bash
python -m unittest tests/test_app.py
```

All 6 test cases run and pass cleanly without warnings.
