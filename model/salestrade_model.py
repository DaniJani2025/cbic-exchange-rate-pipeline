import os
import sys
import logging
from logging.handlers import TimedRotatingFileHandler
from datetime import datetime
import psycopg2
import configparser
from flask import jsonify
from dateutil import parser
from urllib.parse import urlparse
import warnings
from Library.GetLogger import GetLogger
from paths import *


# Temporarily ignore all warnings
# warnings.filterwarnings('ignore')

# Config File Path
config_file_path = str((BASE_DIR / CONFIG_FILE_PATH).resolve())

# Configurations
config = configparser.ConfigParser()
config.read(config_file_path)

# Database Parameters
DATABASE_URL = config.get('Database', 'url')

# File Paths
logs_dir = LOG_DIR

# Max Date
max_date = config.get('Latest Date', 'date')
max_date_obj = parser.parse(max_date)

# Generate log filename with current date
current_date = datetime.now().strftime('%Y-%m-%d')
log_filename = f'salestrade_api_logs_{current_date}.log'
log_filepath = os.path.join(logs_dir, log_filename)
# print(f"Log file path: {log_filepath}")


# Setup logger
log_handler = TimedRotatingFileHandler(
    filename=log_filepath,
    when='midnight',
    interval=1,
    backupCount=7
)
log_handler.setFormatter(logging.Formatter('%(asctime)s: %(levelname)s - %(message)s.', 
                                           datefmt='%Y-%m-%d %I:%M:%S %p'))
log_handler.setLevel(logging.INFO)

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(log_handler)
# logger.addHandler(logging.StreamHandler(sys.stdout))

# logger = GetLogger(log_file_dir="D:/python_task_final/logs",
#                    log_file_name='api.log', file_handler=True, logger_name='app').logger

logger.info("Logging setup complete")

class SalestradeDBHandler:
    last_modified_time = None
    config = None
    stored_dates = []  # Class-level variable to store dates
    count = 0  # Class-level variable to keep track of date queries

    def __init__(self):
        self.valid_date = None
        self.load_config()

    def load_config(self):
        """Reloads the configuration file and updates module-level variables."""
        global DATABASE_URL, max_date, max_date_obj, log_filepath  # Use global to modify these variables
        
        if (self.last_modified_time is None or
            os.path.getmtime(config_file_path) > self.last_modified_time):
            self.config = configparser.ConfigParser()
            self.config.read(config_file_path)
            self.last_modified_time = os.path.getmtime(config_file_path)
            
            # Update module-level variables
            DATABASE_URL = self.config.get('Database', 'url')
            max_date = self.config.get('Latest Date', 'date')
            max_date_obj = parser.parse(max_date)

            # Update log file path
            logs_dir = LOG_DIR
            log_filename = f'salestrade_api_logs_{datetime.now().strftime("%Y-%m-%d")}.log'
            log_filepath = os.path.join(logs_dir, log_filename)

            logger.info("Configuration file reloaded and variables updated.")
        
        # Update class attributes
        self.DATABASE_URL = self.config.get('Database', 'url')
        self.logs_dir = log_filepath

    def db_conn(self):
        try:
            self.load_config()  # Ensure config is up-to-date
            result = urlparse(self.DATABASE_URL)
            username = result.username
            password = result.password
            database = result.path[1:]
            hostname = result.hostname
            port = result.port
            self.conn = psycopg2.connect(
                database=database,
                user=username,
                password=password,
                host=hostname,
                port=port
            )
            self.conn.autocommit = True
            self.cur = self.conn.cursor()
            logger.info('Database Successfully Connected')
            return True
        except Exception as e:
            logger.error("Database connection Error: %s", e)
            return False

    def fetch_currency(self):
        try:
            query = """
                    SELECT DISTINCT "Foreign Currency" FROM public.trading_data
                    """
            self.cur.execute(query)
            results = self.cur.fetchall()
            return results
        except Exception as e:
            logger.error("Query execution Failed: %s", e)
            return []

    def store_all_dates(self):
        """Fetch all dates from the database and store them statically."""
        try:
            query = """
            SELECT DISTINCT "Date" FROM public.trading_data
            """
            self.cur.execute(query)
            all_dates = self.cur.fetchall()
            SalestradeDBHandler.stored_dates = [date[0] for date in all_dates]
            logger.info('Dates stored statically')
        except Exception as e:
            logger.error("Error executing query: %s", e)
            return []

    def fetch_dates(self):
        if SalestradeDBHandler.count == 0:
            # First time fetching dates, store them statically
            self.store_all_dates()
            SalestradeDBHandler.count += 1

        if self.input_date > max_date_obj:
            query_max_dates = """
            SELECT MAX("Date") FROM public.trading_data
            """
            try:
                self.cur.execute(query_max_dates)
                self.date = self.cur.fetchone()
                logger.info('Most Recent Date(single): %s', self.date[0])
                return {'Date': self.date[0]}, 200
            except Exception as e:
                self.conn.rollback()
                logger.warning("Error: %s", e)
                return {}, 500

        self.valid_dates = [date for date in SalestradeDBHandler.stored_dates if date <= self.input_date] ######

        if not self.valid_dates:
            logger.error('No valid dates found for the input date')
            return {}, 400

        self.valid_date = max(self.valid_dates)
        logger.info('Most Recent Date: %s', self.valid_date)
        return {'Date': self.valid_date}, 200
    
    def is_valid_date(self, date_str):
        try:
            parser.parse(date_str)
            return True
        except ValueError:
            return False

    def salestrade_model(self, data, trade):
        input_key = next(iter(data))
        input_key_str = str(input_key).upper()
        input_date_str = data[input_key]

        logger.info("Input Key/Currency: %s", input_key_str)
        logger.info("Input Date: %s", input_date_str)
        logger.info("Trade: %s", trade)
        
        if not self.is_valid_date(input_date_str):
            logger.error('Invalid date format: %s. Expected format is YYYY-MM-DD', input_date_str)
            return jsonify({'error': f'Invalid date format: {input_date_str}. Expected format is YYYY-MM-DD.'}), 400
        
        self.input_date = parser.parse(input_date_str)
        
        if not self.db_conn():
            return jsonify({'error': 'No database connection.'}), 500
        
        recent_date_dict, status_code = self.fetch_dates()

        if status_code == 200:
            recent_date = recent_date_dict['Date']
        elif status_code == 500:
            return jsonify({'error': 'Query execution failed.'}), 500
        elif status_code == 400:
            return jsonify({'error': 'No records before input date.'}), 500

        foreign_currencies = self.fetch_currency()
        recent_date_str = datetime.strftime(recent_date, "%Y-%m-%d")

        key_found = False
        for foreign_currency in foreign_currencies:
            if input_key_str == foreign_currency[0].upper():
                key_found = True
                query = f"""
                SELECT "{trade}" FROM public.trading_data
                WHERE "Date" = '{recent_date_str}'
                AND "Foreign Currency" = '{input_key_str}';
                """
                break

        if not key_found:
            logger.error("Key not found, %s is not a valid currency.", input_key_str)
            return jsonify({'error': f'{input_key_str} not found, please enter a valid currency.'}), 400

        try:
            logger.info("Executing Query: %s", query)
            self.cur.execute(query)
            results = self.cur.fetchall()

            if results:
                return jsonify({trade: results[0][0]}), 200
            else:
                return jsonify({'error': 'No data found for the given query.'}), 404

        except Exception as e:
            self.conn.rollback()
            logger.error("Error Executing Query: %s", e)
            return jsonify({'error': 'Query execution failed.'}), 500
        finally:
            self.cur.close()
            self.conn.close()

