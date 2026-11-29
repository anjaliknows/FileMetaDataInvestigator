
import os
import uuid

from flask import Flask, render_template, request
from werkzeug.utils import secure_filename

from modules.file_identification import identify_file
from modules.image_metadata import extract_image_metadata
from modules.pdf_metadata import extract_pdf_metadata
from modules.docx_metadata import extract_docx_metadata
from modules.xlsx_metadata import extract_xlsx_metadata
from modules.png_metadata import extract_png_metadata


# ==========================================================
# STEP 1: INITIALIZE FLASK APPLICATION
# ==========================================================

app = Flask(__name__)


# ==========================================================
# STEP 2: APPLICATION CONFIGURATION
# ==========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Maximum permitted upload size: 16 MB
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


# ==========================================================
# STEP 3: HOMEPAGE
# ==========================================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================================
# STEP 4: INVESTIGATION DASHBOARD
# ==========================================================

@app.route("/dashboard")
def dashboard():

    return render_template("dashboard.html")


# ==========================================================
# STEP 5: FILE UPLOAD AND IDENTIFICATION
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
    # STEP 6: IDENTIFY THE ACTUAL FILE FORMAT
    # ------------------------------------------------------

    result = identify_file(
        storage_path,
        original_filename
    )

    # Initialize all metadata results
    result["image_metadata"] = None
    result["pdf_metadata"] = None
    result["docx_metadata"] = None
    result["xlsx_metadata"] = None
    result["png_metadata"] = None

    # ------------------------------------------------------
    # STEP 7: IMAGE METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "JPEG image":

        result["image_metadata"] = extract_image_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 8: PDF METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "PDF document":

        result["pdf_metadata"] = extract_pdf_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 9: WORD DOCUMENT METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "DOCX document":

        result["docx_metadata"] = extract_docx_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 10: EXCEL WORKBOOK METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "XLSX spreadsheet":

        result["xlsx_metadata"] = extract_xlsx_metadata(
            storage_path
        )

    # ------------------------------------------------------
    # STEP 11: PNG METADATA EXTRACTION
    # ------------------------------------------------------

    if result["actual_format"] == "PNG image":

        result["png_metadata"] = extract_png_metadata(
            storage_path
       )

    # ------------------------------------------------------
    # STEP 12: STORE EVIDENCE REFERENCE
    # ------------------------------------------------------

    result["stored_filename"] = unique_filename

    # ------------------------------------------------------
    # STEP 13: DISPLAY INVESTIGATION RESULTS
    # ------------------------------------------------------

    return render_template(
        "results.html",
        result=result
    )


# ==========================================================
# STEP 14: HANDLE FILE SIZE ERRORS
# ==========================================================

@app.errorhandler(413)
def file_too_large(error):

    return render_template(
        "upload.html",
        error="File is too large. Maximum size allowed is 16 MB."
    ), 413


# ==========================================================
# STEP 15: RUN FLASK APPLICATION
# ==========================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
