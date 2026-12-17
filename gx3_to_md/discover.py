from pathlib import Path
from gx3cli.gx3_project_paths import resolve_project_root
from gx3cli.gx3_comment_store import read_comment_records
import sqlite3

SAMPLE_PROGRAM = Path(r"C:\Users\642592\OneDrive - TMNA\Documents\03_Projects\GX3-To-Plaintext\samples\Stud-Bolt-Tightening-L3.gx3")

# Extracts roots from sample program
root = resolve_project_root(SAMPLE_PROGRAM)
print("Extracted root:", root)


def search_for_comments():
    # Search each file in the extracted root for device data and comment data and prints out matches to the console
    for file in root.rglob("*.db"):
        if file.is_file():

            connection = None

            # Performs the search in each file, matching with 'DEVICE_DATA' and 'COMMENT_DATA'
            try:
                connection = sqlite3.connect(f"{file.resolve().as_uri()}?mode=ro", uri=True)
                rows = connection.execute("SELECT name FROM sqlite_master WHERE type='table'")

                for row in rows:
                    if row[0].upper() == "DEVICE_DATA":
                        print(f"{file.relative_to(root)} contains DEVICE_DATA")
                    elif row[0].upper() == "COMMENT_DATA":
                        print(f"{file.relative_to(root)} contains COMMENT_DATA")
                    

            # Some files may not be able to be opened by sqlite
            except sqlite3.Error as err:
                print(f"{file.relative_to(root)} threw exception: {err}.")

            # Close the connection
            finally:
                if connection is not None:
                    connection.close()

def read_comments():

    for file in root.rglob("*_DC.db"):

        print(f"Comments in {file.relative_to(root)}:")
        
        if file.is_file():

            for record in list(read_comment_records(file))[:11]:
                print(record[0], record[2].values())

        print("\n" * 5)


read_comments()