from selenium import webdriver
from sqlalchemy import create_engine
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import logging
from Library.GetLogger import GetLogger
import psycopg2
import configparser
import pandas as pd
from psycopg2 import sql
from PyPDF2 import PdfReader
from datetime import datetime
from pathlib import Path
import os
import re
import time
from paths import *




class SeleniumHandler:

    def __init__(self):
        try: 
            self.config = configparser.ConfigParser(interpolation=None)
            self.config.read(CONFIG_FILE_PATH)

            # Database config
            self.db_url = self.config.get('Database', 'url')
            self.table_name = self.config.get('Database', 'table_name')

            # Portal Url
            self.PORTAL_URL = self.config.get('CBIC Portal', 'page')

            # File Paths
            self.download_dir = str((BASE_DIR / "documents").resolve())
            self.input_dir = DATA_DIR
            self.processed_dir = PROCESSED_DIR
            self.excel_dir = EXCEL_DIR
            self.logs_dir = LOG_DIR

            # RegEx Patterns
            self.currency_pattern = r'\d+\.\s+([A-Za-z\s]+)\s+(\d+\.\d+)\s+(\d+\.\d+)'
            self.date_pattern = r'dated.(\d+.\d+.\d+)'

            # X-Paths
            self.EN_DOCS = self.config.get('X-PATHS', 'en_docs')
            # self.HINDI_DOCS = self.config.get('X-PATHS', 'hindi_docs')

            try:
                dir_paths = [
                    self.download_dir,
                    self.input_dir,
                    self.processed_dir,
                    self.excel_dir,
                    self.logs_dir
                ]

                for dir_path in dir_paths:
                    os.makedirs(dir_path, exist_ok=True)
                
                # Setup Logger
                self.get_logger()

                print("Successfuly created relavant directories.")
                self.logger.info("Successfuly created relavant directories")
            except Exception as e:
                print("Error making relevant directories: ", e)
        except Exception as e:
            print("Error initializing veriables.")

    def get_logger(self):
        logging.basicConfig(
        filename=os.path.join(self.logs_dir, "Bot_logs.log"),
        filemode='w',
        level=logging.INFO,
        format='%(asctime)s: %(levelname)s - %(message)s.',
        datefmt='%Y:%m:%d %I:%M:%S %p')
        self.logger = logging.getLogger(__name__)

    def initialize_driver(self):
        chrome_options = Options()

        chrome_prefs = {
            "download.default_directory": self.download_dir,  # Directory where files will be downloaded
            "download.prompt_for_download": False,            # Disable download prompt
            "download.directory_upgrade": True,               # Allow automatic upgrade of the download directory
            "plugins.always_open_pdf_externally": True,       # Automatically download PDFs instead of opening them
            "safebrowsing.enabled": False,                    # Disable Safe Browsing to allow downloading unverified files
            "detach": True                                    
        }
        chrome_options.add_experimental_option("prefs", chrome_prefs)

        return webdriver.Chrome(
            options=chrome_options
        )

    def wait_for_download(self, timeout=60):
        """
        Waits for a new file to appear in the download directory, and waits until it has finished downloading.
        """
        initial_files = set(os.listdir(self.download_dir))  # Initial state of the directory
        end_time = time.time() + timeout  # Set the end time for timeout
        
        while time.time() < end_time:
            current_files = set(os.listdir(self.download_dir))
            new_files = current_files - initial_files
            
            if new_files:
                for file in new_files:
                    file_path = os.path.join(self.download_dir, file)
                    
                    # If the file is a PDF (no tmp extension)
                    if file.endswith('.pdf') and not file.endswith('.tmp'):
                        # Ensure that the file is no longer being written (i.e., its size is stable)
                        initial_size = os.path.getsize(file_path)
                        time.sleep(1)  # Wait for a moment before checking again
                        final_size = os.path.getsize(file_path)
                        
                        # If the file size hasn't changed, the download is finished
                        if initial_size == final_size:
                            return file  # Return the fully downloaded file
                
            time.sleep(1)  # Check every second
            
        raise TimeoutError(f"No new file appeared within {timeout} seconds.")

    def download_pdfs(self):
        try:
            pdfs = self.driver.find_elements(By.XPATH, self.EN_DOCS)
            number_of_pdfs = len(pdfs)

            self.logger.info('Successfully started page')
            print(f"{number_of_pdfs} PDFs found, Downloading...")
            self.logger.info(f'{number_of_pdfs} PDFs found, Downloading..')

            tbody = self.driver.find_element(By.XPATH, "//tbody[@class='customizeHeight custom-scroll-bar']")
            tbody.find_elements(By.XPATH, "//span[@class='chapter-detail-text']")
            date_txt = tbody.text
            all_dates = re.findall(self.date_pattern, date_txt)
            limited_dates = all_dates[:number_of_pdfs]
            print(f"Dates Found: {limited_dates}")
            self.logger.info("Dates Found: %s", limited_dates)

            for self.i in range(number_of_pdfs):
                pdf = pdfs[self.i]
                self.driver.execute_script("arguments[0].scrollIntoView(true);", pdf)
                self.driver.execute_script("arguments[0].click();", pdf)
                print(f"PDF {self.i+1} Downloaded to directory 'documents'.")
                self.logger.info("PDF %s Downloaded to directory 'documents'", self.i + 1)

                # Wait for the file to be downloaded before proceeding to the next one
                try:
                    new_files = self.wait_for_download()
                    print(f"Downloaded file: {new_files}")
                    self.logger.info("Downloaded file: %s", new_files)

                    cleaned_date = datetime.strptime(limited_dates[self.i], "%d.%m.%Y").strftime("%d-%m-%Y")
                    print(f'Extracted Date: {cleaned_date}.')
                    self.logger.info('Extracted Date: %s', cleaned_date)

                    # If it's the first file, update the latest date in the config
                    if self.i == 0:
                        print(f"Latest Date Found: {cleaned_date}")
                        self.logger.info(f"Latest Date Found: {cleaned_date}")
                        self.config.set('Latest Date', 'date', cleaned_date)
                        with open(CONFIG_FILE_PATH, 'w') as configfile:
                            self.config.write(configfile)
                        print("Stored Latest Date in config file")
                        self.logger.info("Stored Latest Date in config file")

                    self.rename_pdfs(cleaned_date)

                except TimeoutError as e:
                    print(f"Failed to detect the downloaded file in the directory: {e}")
                    self.logger.error(f"Failed to detect the downloaded file in the directory: {e}")

        except Exception as e:
            print(f"Error during PDF download process: {e}")
            self.logger.error(f"Error during PDF download process: {e}")

    def rename_pdfs(self, date):
        try:
            print(f"Renaming PDF to {date}.")
            self.logger.info('Renaming PDF to %s', date)
            parent_dir = os.path.dirname(self.input_dir)
            processed_dir = os.path.join(parent_dir, "processed_pdfs") #### Changed from "Processed_Pdfs"

            pdf_files = [f for f in os.listdir(self.input_dir) if f.endswith('.pdf')]

            for filename in pdf_files:
                old_filepath = os.path.join(self.input_dir, filename)
                new_filename = f'{date}.pdf'
                new_filepath = os.path.join(self.input_dir, new_filename)
                processed_filepath = os.path.join(processed_dir, new_filename)

                if os.path.exists(old_filepath):
                    os.rename(old_filepath, new_filepath)
                    os.rename(new_filepath, processed_filepath)
                    print(f"Moved file '{date}.pdf' to '{processed_dir}'.")
                    self.logger.info("Moved file '%s.pdf' to '%s'", date, processed_dir)
                else:
                    print(f"File '{old_filepath}' does not exist.")
                    self.logger.error('File %s does not exist', old_filepath)
        except Exception as e:
            print(f"Failed to rename PDF {self.i} for Date: {date}.")
            self.logger.error('Failed to rename PDF %s for Date: %s. "\n"Error: %s', self.i, date, e)
            raise

    def cleanup(self):
        try:
            print("Cleaning up: quitting WebDriver.")
            self.logger.info("Cleaning up: quitting WebDriver")
            self.driver.quit()

            print("Deleting Files from processed_pdfs.")
            self.logger.info("Deleting Files from processed_pdfs")
            
            files = os.listdir(self.processed_dir)

            # Iterate through the list of files and delete each one
            for file in files:
                file_path = os.path.join(self.processed_dir, file)
                if os.path.isfile(file_path):
                    os.remove(file_path)  # Delete the file
                    print(f"Deleted {file_path}.")
                    self.logger.info(f"Deleted {file_path}")
                else:
                    print(f"Skipping non-file {file_path}.")
                    self.logger.info(f"Skipping non-file {file_path}")

        except Exception as e:
            print(f"Error while performing Cleanup: {e}")
            self.logger.error(f"Error while quitting performing Cleanup: {e}")

    def extract_pdfs(self):
        processed_files = [f for f in os.listdir(self.processed_dir) if f.endswith('.pdf')]
        all_data = []

        for pdf_file in processed_files:
            pdf_path = os.path.join(self.processed_dir, pdf_file)
            reader = PdfReader(pdf_path)
            date_str = pdf_file.split('.')[0]
            try:
                dates = datetime.strptime(date_str, "%d-%m-%Y")
            except ValueError:
                print(f"Date parsing failed for file: {pdf_file}")
                self.logger.error("Date parsing failed for file: %s", pdf_file)
                continue

            data = {
                'Date': [],
                'Foreign Currency': [],
                'Import Rates': [],
                'Export Rates': []
            }

            for page in reader.pages:
                pdf_text = page.extract_text()
                currency_matches = re.findall(self.currency_pattern, pdf_text)
                
                for currency_match in currency_matches:
                    foreign_currency = currency_match[0].strip()
                    import_rate = float(currency_match[1])
                    export_rate = float(currency_match[2])
                    
                    data['Date'].append(dates)
                    data['Foreign Currency'].append(foreign_currency)
                    data['Import Rates'].append(import_rate)
                    data['Export Rates'].append(export_rate)

            df = pd.DataFrame(data)
            df['Foreign Currency'] = df['Foreign Currency'].str.upper()
            all_data.append(df)

        consolidated_df = pd.concat(all_data, ignore_index=True)

        try:
            self.excel_file_path = os.path.join(self.excel_dir, "merged_excel.xlsx")
            with pd.ExcelWriter(self.excel_file_path, engine="openpyxl") as writer:
                consolidated_df.to_excel(writer, sheet_name='All Data', index=False)
            print(f"Excel file saved successfully to {self.excel_file_path}")
            self.logger.info("Excel file saved successfully to '%s'", self.excel_file_path)
        except PermissionError as e:
            print(f"PermissionError: {e}")
            self.logger.error("PermissionError: ", e)
        except Exception as e:
            print(f"An error occurred: {e}")
            self.logger.error("An Error occurred: %s", e)

    def upload_to_postgres(self):
        engine = create_engine(self.db_url)

        try:
            df = pd.read_excel(self.excel_file_path, sheet_name='All Data')
            df.to_sql(self.table_name, engine, if_exists='replace', index=False)
            print("Data has been uploaded to PostgreSQL successfully.")
            self.logger.info("Data has been uploaded to PostgreSQL successfully")
        except Exception as e:
            print(f"An error occurred while uploading to PostgreSQL: {e}")
            self.logger.error("An error occurred: %s", e)

    def start_process(self):
        try:     
            self.driver = self.initialize_driver()
            self.driver.maximize_window()
            self.driver.get(self.PORTAL_URL)
            self.driver.implicitly_wait(10)
            
            self.download_pdfs()
            self.extract_pdfs()
            self.cleanup()
            self.upload_to_postgres()

            # return True
        except Exception as e:
            print(f"Failed to Start Process... {e}")

if __name__ == "__main__":
    handler = SeleniumHandler()
    handler.start_process()
