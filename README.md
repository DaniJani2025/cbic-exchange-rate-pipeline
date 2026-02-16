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

### 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure database
Edit config.ini:
[Database]
url = postgresql+psycopg2://postgres:password@localhost:5432/salestrade
table_name = trading_data

### Run the Pipeline
```bash
python main.py
```

This will:

- download PDFs
- extract exchange rates
- store data in database
- generate Excel output

Excel output: excels/merged_excel.xlsx

### Run the API
```bash
python app.py
```

### API runs at:
http://localhost:9000
http://127.0.0.1:9000/
http://<your-ip>>:9000/

## API Endpoints

### Start Data Download Bot

Running the app.py starts the automated PDF download and processing job(main.py), if not done manually already.

**Endpoint**

GET /salestrade/start_bot

**Response**

```json
{
  "message": "Bot execution started, Please wait for the notification once it's finished...."
}
```

---

### Check Bot Status

Returns the current execution state of the bot.

**Endpoint**

GET /salestrade/bot_status

**Response**

```json
{
  "is_running": false,
  "is_finished": true,
  "message": "Bot execution finished successfully."
}
```

---

### Get Exchange Rate

Retrieve exchange rate for a currency on a given date.

**Endpoint**

POST /salestrade/{trade}

**Path parameter**

- `trade` → Import Rates or Export Rates

**Body (form data)**

```
USD=2024-01-15
```

**Example**

POST /salestrade/Import Rates

**Response**

```json
{
  "Import Rates": 83.21
}
```
