# CBIC Exchange Rate Pipeline

Automates downloading CBIC exchange rate PDFs, extracts currency rates by date, normalizes the data, stores it in a database, and exposes it via an API for historical queries.

---

## 🚀 Features

- Automatically downloads CBIC exchange rate PDFs  
- Extracts import/export currency rates using pattern matching  
- Normalizes and stores structured data  
- Generates consolidated Excel output  
- Provides API endpoints for querying historical rates  
- Creates required directories automatically  
- Optional automatic database creation  

---

## 📊 Data Source

The Central Board of Indirect Taxes and Customs (CBIC) publishes exchange rates used for customs valuation.

Each PDF includes:

- Foreign currency  
- Import rate (INR)  
- Export rate (INR)  
- Effective date  

---

## 🛠 Tech Stack

- Python  
- Selenium  
- PyPDF2  
- Pandas  
- PostgreSQL  
- SQLAlchemy  
- Flask  

---

## ⚙️ Requirements

- Python 3.9+  
- Google Chrome installed  
- ChromeDriver (matching your Chrome version)  
- PostgreSQL running locally  

---

## ⚙️ Setup

### 1️⃣ Clone the repository

```bash
git clone https://github.com/DaniJani2025/cbic-exchange-rate-pipeline.git
cd cbic-exchange-rate-pipeline
```

## 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate
```

## 3. Install dependencies
```bash
pip install -r requirements.txt
```

## 4. Configure database
Edit config.ini:
[Database]
url = postgresql+psycopg2://postgres:password@localhost:5432/salestrade
table_name = trading_data

## Run the Pipeline
```bash
python main.py
```

This will:

- download PDFs
- extract exchange rates
- store data in database
- generate Excel output

Excel output: excels/merged_excel.xlsx

## Run the API
```bash
python app.py
```

## API runs at:
http://localhost:9000
