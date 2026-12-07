
import os
import uuid
import sqlite3
from datetime import datetime

from flask import Flask, render_template, request
from werkzeug.utils import secure_filename

from modules.file_identification import identify_file
from modules.image_metadata import extract_image_metadata
from modules.pdf_metadata import extract_pdf_metadata
from modules.docx_metadata import extract_docx_metadata
from modules.xlsx_metadata import extract_xlsx_metadata
from modules.png_metadata import extract_png_metadata
from modules.file_integrity import calculate_file_hashes


# ==========================================================
# STEP 1: INITIALIZE FLASK APPLICATION
# ==========================================================

app = Flask(__name__)


# ==========================================================
# STEP 2: APPLICATION CONFIGURATION
# ==========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

DATABASE_FOLDER = os.path.join(BASE_DIR, "database")

DATABASE_PATH = os.path.join(
    DATABASE_FOLDER,
    "investigations.db"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DATABASE_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Maximum permitted upload size: 16 MB
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

SUPPORTED_FORMATS = [
    "JPEG image",
    "PNG image",
    "PDF document",
    "DOCX document",
    "XLSX spreadsheet"
]


# ==========================================================
# STEP 3: DATABASE CONNECTION
# ==========================================================

def get_db_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================================
# STEP 4: INITIALIZE INVESTIGATION DATABASE
# ==========================================================

def initialize_database():

    connection = get_db_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS investigations (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                original_filename TEXT NOT NULL,

                stored_filename TEXT NOT NULL UNIQUE,

                file_extension TEXT,

                actual_format TEXT,

                claimed_mime TEXT,

                actual_mime TEXT,

                detection_method TEXT,

                extension_matches INTEGER,

                file_size INTEGER,

                file_size_kb REAL,

                md5 TEXT,

                sha256 TEXT,

                uploaded_at TEXT NOT NULL

            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_investigations_format
            ON investigations(actual_format)
        """)

        connection.commit()

    finally:

        connection.close()


# Create database and table when application starts
initialize_database()


# ==========================================================
# STEP 5: SAVE INVESTIGATION RECORD
# ==========================================================

def save_investigation(result):

    hashes = result.get("file_hashes") or {}

    extension_matches = result.get("extension_matches")

    if extension_matches is True:
        extension_matches = 1

    elif extension_matches is False:
        extension_matches = 0

    else:
        extension_matches = None

    uploaded_at = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    connection = get_db_connection()

    try:

        cursor = connection.execute("""

            INSERT INTO investigations (

                original_filename,
                stored_filename,
                file_extension,
                actual_format,
                claimed_mime,
                actual_mime,
                detection_method,
                extension_matches,
                file_size,
                file_size_kb,
                md5,
                sha256,
                uploaded_at

            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

        """, (

            result.get("filename"),
            result.get("stored_filename"),
            result.get("file_extension"),
            result.get("actual_format"),
            result.get("claimed_mime"),
            result.get("actual_mime"),
            result.get("detection_method"),
            extension_matches,
            result.get("file_size"),
            result.get("file_size_kb"),
            hashes.get("md5"),
            hashes.get("sha256"),
            uploaded_at

        ))

        connection.commit()

        return cursor.lastrowid

    finally:

        connection.close()


# ==========================================================
# STEP 6: HOMEPAGE
# ==========================================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================================
# STEP 7: DYNAMIC INVESTIGATION DASHBOARD
# ==========================================================

@app.route("/dashboard")
def dashboard():

    connection = get_db_connection()

    try:

        # ----------------------------------------------
        # TOTAL INVESTIGATION STATISTICS
        # ----------------------------------------------

        statistics = connection.execute("""

            SELECT

                COUNT(*) AS total_files,

                COALESCE(SUM(file_size), 0)
                    AS total_storage_bytes,

                SUM(
                    CASE
                        WHEN sha256 IS NOT NULL
                        AND sha256 != ''
                        THEN 1
                        ELSE 0
                    END
                ) AS integrity_records,

                SUM(
                    CASE
                        WHEN extension_matches = 1
                        THEN 1
                        ELSE 0
                    END
                ) AS format_matches,

                SUM(
                    CASE
                        WHEN extension_matches = 0
                        THEN 1
                        ELSE 0
                    END
                ) AS extension_mismatches

            FROM investigations

        """).fetchone()

        # ----------------------------------------------
        # FORMAT DISTRIBUTION
        # ----------------------------------------------

        format_rows = connection.execute("""

            SELECT
                actual_format,
                COUNT(*) AS file_count

            FROM investigations

            GROUP BY actual_format

        """).fetchall()

        format_lookup = {
            row["actual_format"]: row["file_count"]
            for row in format_rows
        }

        format_counts = [

            {
                "format": file_format,
                "count": format_lookup.pop(file_format, 0)
            }

            for file_format in SUPPORTED_FORMATS

        ]

        # Include other or unidentified formats
        for file_format, count in format_lookup.items():

            format_counts.append({

                "format": file_format or "Unknown format",

                "count": count

            })

        # ----------------------------------------------
        # RECENT INVESTIGATIONS
        # ----------------------------------------------

        recent_rows = connection.execute("""

            SELECT

                id,
                original_filename,
                stored_filename,
                actual_format,
                file_extension,
                extension_matches,
                file_size,
                md5,
                sha256,
                uploaded_at

            FROM investigations

            ORDER BY id DESC

            LIMIT 10

        """).fetchall()

        recent_investigations = [

            dict(row) for row in recent_rows

        ]

        # Convert SQLite result into a normal dictionary
        stats = {

            "total_files": statistics["total_files"] or 0,

            "total_storage_bytes":
                statistics["total_storage_bytes"] or 0,

            "integrity_records":
                statistics["integrity_records"] or 0,

            "format_matches":
                statistics["format_matches"] or 0,

            "extension_mismatches":
                statistics["extension_mismatches"] or 0

        }

        return render_template(

            "dashboard.html",

            stats=stats,

            format_counts=format_counts,

            recent_investigations=recent_investigations

        )

    finally:

        connection.close()


# ==========================================================
# STEP 8: FILE UPLOAD AND IDENTIFICATION
# ==========================================================

@app.route("/upload", methods=["GET", "POST"])
def upload():

    # Display upload page
    if request.method == "GET":

        return render_template("upload.html")

    # Receive uploaded file
    uploaded_file = request.files.get("file")

    # Validate file selection
    if uploaded_file is None or not uploaded_file.filename:

        return render_template(
            "upload.html",
            error="Please select a file before submitting."
        ), 400

    # Secure original filename
    original_filename = secure_filename(
        uploaded_file.filename
    ) or "unnamed_file"

    # Generate unique storage filename
    unique_filename = uuid.uuid4().hex + ".evidence"

    storage_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        unique_filename
    )

    # Save uploaded evidence copy
    uploaded_file.save(storage_path)

    # ------------------------------------------------------
    # STEP 9: FILE INTEGRITY HASH CALCULATION
    # ------------------------------------------------------

    file_hashes = calculate_file_hashes(storage_path)

    # ------------------------------------------------------
    # STEP 10: IDENTIFY THE ACTUAL FILE FORMAT
    # ------------------------------------------------------

    result = identify_file(
        storage_path,
        original_filename
    )

    result["file_hashes"] = file_hashes

    # Initialize all metadata results
    result["image_metadata"] = None
    result["pdf_metadata"] = None
    result["docx_metadata"] = None
    result["xlsx_metadata"] = None
    result["png_metadata"] = None

    # ------------------------------------------------------
    # STEP 11: IMAGE METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "JPEG image":

        result["image_metadata"] = extract_image_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 12: PDF METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "PDF document":

        result["pdf_metadata"] = extract_pdf_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 13: WORD DOCUMENT METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "DOCX document":

        result["docx_metadata"] = extract_docx_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 14: EXCEL WORKBOOK METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "XLSX spreadsheet":

        result["xlsx_metadata"] = extract_xlsx_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 15: PNG METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "PNG image":

        result["png_metadata"] = extract_png_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 16: STORE EVIDENCE REFERENCE
    # ------------------------------------------------------

    result["stored_filename"] = unique_filename

    # ------------------------------------------------------
    # STEP 17: SAVE INVESTIGATION TO SQLITE DATABASE
    # ------------------------------------------------------

    result["investigation_id"] = save_investigation(
        result
    )

    # ------------------------------------------------------
    # STEP 18: DISPLAY INVESTIGATION RESULTS
    # ------------------------------------------------------

    return render_template(
        "results.html",
        result=result
    )


# ==========================================================
# STEP 19: HANDLE FILE SIZE ERRORS
# ==========================================================

@app.errorhandler(413)
def file_too_large(error):

    return render_template(
        "upload.html",
        error="File is too large. Maximum size allowed is 16 MB."
    ), 413


# ==========================================================
# STEP 20: RUN FLASK APPLICATION
# ==========================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
