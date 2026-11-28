
from datetime import datetime, date

from openpyxl import load_workbook


# ==================================================
# STEP 1: FORMAT EXCEL DATE VALUES
# ==================================================

def format_xlsx_date(value):
    """
    Convert Excel workbook metadata dates
    into readable date and time values.
    """

    if value is None:
        return None

    if isinstance(value, datetime):

        formatted = value.strftime(
            "%d %B %Y, %H:%M:%S"
        )

        if value.tzinfo is not None and value.utcoffset() is not None:

            offset = value.strftime("%z")

            if offset:

                offset = offset[:3] + ":" + offset[3:]

                return f"{formatted} (UTC{offset})"

        return formatted + " (timezone not specified)"

    if isinstance(value, date):

        return value.strftime(
            "%d %B %Y"
        ) + " (time not specified)"

    return str(value)


# ==================================================
# STEP 2: EXTRACT XLSX METADATA
# ==================================================

def extract_xlsx_metadata(file_path):
    """
    Extract metadata and workbook information
    from an XLSX file using OpenPyXL.

    The file is opened as a binary stream so that
    OpenPyXL can read evidence copies that have
    a custom .evidence extension.
    """

    result = {

        "readable": False,

        "sheet_count": None,

        "sheet_names": [],

        "active_sheet": None,

        "workbook_metadata": {},

        "warnings": []

    }

    workbook = None
    file_stream = None

    try:

        # --------------------------------------------------
        # STEP 3: OPEN FILE AS A BINARY STREAM
        # --------------------------------------------------

        file_stream = open(file_path, "rb")

        workbook = load_workbook(
            filename=file_stream,
            read_only=True,
            data_only=False
        )

        # --------------------------------------------------
        # STEP 4: EXTRACT WORKSHEET INFORMATION
        # --------------------------------------------------

        result["sheet_names"] = list(
            workbook.sheetnames
        )

        result["sheet_count"] = len(
            result["sheet_names"]
        )

        active_sheet = workbook.active

        if active_sheet is not None:

            result["active_sheet"] = active_sheet.title

        # --------------------------------------------------
        # STEP 5: ACCESS WORKBOOK PROPERTIES
        # --------------------------------------------------

        properties = workbook.properties

        fields = {

            "Title": "title",

            "Subject": "subject",

            "Creator": "creator",

            "Description": "description",

            "Keywords": "keywords",

            "Category": "category",

            "Created": "created",

            "Modified": "modified",

            "Last Modified By": "lastModifiedBy",

            "Revision": "revision",

            "Identifier": "identifier",

            "Language": "language",

            "Content Status": "contentStatus",

            "Version": "version"

        }

        # --------------------------------------------------
        # STEP 6: EXTRACT AVAILABLE METADATA
        # --------------------------------------------------

        for display_name, property_name in fields.items():

            value = getattr(
                properties,
                property_name,
                None
            )

            if value is None:
                continue

            # Format date fields
            if display_name in ("Created", "Modified"):

                value = format_xlsx_date(value)

            elif isinstance(value, str):

                value = value.strip()

            # Ignore empty fields
            if value == "":
                continue

            result["workbook_metadata"][display_name] = value

        # --------------------------------------------------
        # STEP 7: MARK WORKBOOK AS READABLE
        # --------------------------------------------------

        result["readable"] = True

        # --------------------------------------------------
        # STEP 8: CHECK MISSING METADATA
        # --------------------------------------------------

        if not result["workbook_metadata"]:

            result["warnings"].append(
                "No standard Excel workbook metadata fields were found."
            )

        return result

    except Exception as error:

        result["warnings"].append(
            f"Excel workbook processing failed: {type(error).__name__}"
        )

        return result

    finally:

        # Close workbook and file stream safely
        if workbook is not None:

            workbook.close()

        if file_stream is not None and not file_stream.closed:

            file_stream.close()


# ==================================================
# END OF XLSX METADATA MODULE
# ==================================================
