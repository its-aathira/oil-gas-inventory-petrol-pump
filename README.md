# PumpManager Pro v5.0 ⛽

A premium, modern inventory management system and financial ledger tailored for petrol pumps, service stations, and gas cylinder distributors. Built using Python, Flask, SQLite, and Bootstrap 5.

---

## 🌟 Key Features

### 1. Unified Dashboard
- **Daily Metrics:** Real-time displays of today's Oil Revenue, Gas Revenue, Grand Total, and Supplier Pending Balance.
- **Low Stock Alerts:** Automatically lists products falling below 10 units.
- **Pending Deliveries:** Tracks incoming stock arrivals with instant "Mark Received" controls.
- **Today's Daily Sales Log:** Complete list of all transactions recorded for the active date.

### 2. Dedicated Oil & Lubricants Management
- Complete list of active oil stocks, rates, and unit cost prices.
- Record sales directly or via quick-entry loggers.
- Log stock arrivals and supplier payments.

### 3. Dedicated Gas Cylinders Management
- **Refill vs. New Connection Pricing:** Supports charging two distinct rates for the same cylinder type depending on whether the sale is a refill or a connection setup.
- **Quick-Sale Cylinder Cards:** Big, color-coded, one-click buttons for registering rapid gas refills and new connections.
- **Gas Invoices & Payments:** Independent tracking of cylinder supplier invoices.

### 4. Advanced Supplier Ledger & Invoices
- **Multi-Product Invoicing:** Log stock arrivals (quantities) with blank bill amounts, then log a single combined supplier invoice (including GST and extra charges) once to avoid duplicated pending balances.
- **Payment tracking:** Record payment amount and notes, immediately reducing the pending balance.

### 5. Monthly Reports Hub
- Filter sales by Month/Year.
- Generate and download clean, organized **CSVs** for Excel/Google Sheets.
- Open dynamic **Printable Web Reports** with automatic totals formatted for physical prints.

---

## 🛠️ Technology Stack
- **Backend:** Python, Flask, Flask-SQLAlchemy (ORM)
- **Database:** SQLite (No external setup required; self-configuring database)
- **Frontend:** HTML5, CSS3, JavaScript (ES6+), Bootstrap 5 (Glassmorphic dark design theme)

---

## 🚀 Getting Started

### Prerequisites
Ensure you have **Python 3.8+** installed on your system.

### Installation & Run

1. **Clone/Download the repository** to your local machine.
2. **Open Terminal or Command Prompt** inside the project folder:
   ```bash
   cd "Oil & Gas App"
   ```
3. **Set up a virtual environment:**
   - **macOS / Linux:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
   - **Windows:**
     ```cmd
     python -m venv venv
     venv\Scripts\activate
     ```
4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
5. **Launch the application:**
   ```bash
   python app.py
   ```
6. Open your browser and navigate to **[http://127.0.0.1:5000](http://127.0.0.1:5000)**.

---

## 🔒 Security Note
Admin actions (such as deleting items) require entering a verification PIN. The default administrative PIN is: `1234`.
