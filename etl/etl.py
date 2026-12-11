import duckdb
import requests
import zipfile
import tempfile
import os

def download_and_unzip(url: str, extract_path: str = ".") -> None:
    """
    Downloads a zip file to a temporary location, extracts its contents, and then deletes the zip file.

    Args:
        url (str): The URL of the zip file.
        extract_path (str, optional): The path to extract the zip file to. Defaults to the current directory.

    Raises:
        requests.exceptions.RequestException: If there is an error downloading the file.
        zipfile.BadZipFile: If the downloaded file is not a valid zip file.
        Exception: For any other unexpected error.
    """
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()

        with tempfile.NamedTemporaryFile(delete=False) as temp_zip:  # create temporary file
            for chunk in response.iter_content(chunk_size=8192):
                temp_zip.write(chunk)
            temp_zip_path: str = temp_zip.name

        with zipfile.ZipFile(temp_zip_path) as zf:
            zf.extractall(extract_path)

        os.remove(temp_zip_path)  # Delete the temporary zip file

        print(f"Successfully downloaded and extracted from {url} to {extract_path}")

    except requests.exceptions.RequestException as e:
        print(f"Error downloading the file: {e}")
    except zipfile.BadZipFile:
        print("Error: The downloaded file is not a valid zip file.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

# Download and unzip the SQLite database
url: str = "https://github.com/f1db/f1db/releases/latest/download/f1db-sqlite.zip"

download_and_unzip(url, extract_path=".")

db_path = "f1db_local.duckdb"

conn = duckdb.connect(db_path)

create_query = """
attach 'f1db.db' as f1db (type sqlite, READ_ONLY);

-- Copy over the tables from the SQLite database
create or replace table driver as
select * from f1db.driver;

create or replace table race as
select * from f1db.race;

create or replace table grand_prix as
select * from f1db.grand_prix;

create or replace table constructor as
select * from f1db.constructor;

create or replace table race_result as
select * from f1db.race_result;

-- Ratings are computed by calculate_elo.py
drop view if exists elo_calc;
"""

print("Updating the local database")
conn.execute(create_query)

conn.close()
