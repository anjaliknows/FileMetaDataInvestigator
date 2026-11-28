
from datetime import datetime

from docx import Document


# ==================================================
# STEP 1: FORMAT WORD DOCUMENT DATES
# ==================================================

def format_docx_date(value):
    """
    Convert Word document datetime values into
    a readable date and time.

    Example:
    20 November 2026, 10:30:00
    """

    if value is None:
        return None

    if not isinstance(value, datetime):
        return str(value)

    formatted = value.strftime(
        "%d %B %Y, %H:%M:%S"
    )

    # Preserve timezone information if it exists.
    if value.tzinfo is not None and value.utcoffset() is not None:

        offset = value.strftime("%z")

        if offset:
            offset = offset[:3] + ":" + offset[3:]

            return f"{formatted} (UTC{offset})"

    return formatted + " (timezone not specified)"


# ==================================================
# STEP 2: EXTRACT WORD DOCUMENT METADATA
# ==================================================

def extract_docx_metadata(file_path):
    """
    Extract standard metadata from a Microsoft Word
    DOCX document using python-docx.

    Returns:
        Dictionary containing document metadata,
        readability status and extraction warnings.
    """

    result = {

        "readable": False,

        "document_metadata": {},

        "warnings": []

    }

    try:

        # --------------------------------------------------
        # STEP 3: OPEN THE WORD DOCUMENT
        # --------------------------------------------------

        document = Document(file_path)

        # Access document core properties.
        properties = document.core_properties

        # --------------------------------------------------
        # STEP 4: DEFINE METADATA FIELDS
        # --------------------------------------------------

        fields = {

            "Title": "title",

            "Subject": "subject",

            "Author": "author",

            "Keywords": "keywords",

            "Comments": "comments",

            "Category": "category",

            "Created": "created",

            "Modified": "modified",

            "Last Modified By": "last_modified_by",

            "Revision": "revision",

            "Identifier": "identifier",

            "Language": "language",

            "Content Status": "content_status",

            "Version": "version"

        }

        # --------------------------------------------------
        # STEP 5: EXTRACT AVAILABLE METADATA
        # --------------------------------------------------

        for display_name, property_name in fields.items():

            value = getattr(
                properties,
                property_name,
                None
            )

            if value is None:
                continue

            # Format date fields.
            if display_name in ("Created", "Modified"):

                value = format_docx_date(value)

            elif isinstance(value, str):

                value = value.strip()

            # Ignore empty string values.
            if value == "":
                continue

            result["document_metadata"][display_name] = value

        # --------------------------------------------------
        # STEP 6: CHECK DOCUMENT READABILITY
        # --------------------------------------------------

        result["readable"] = True

        # --------------------------------------------------
        # STEP 7: REPORT MISSING METADATA
        # --------------------------------------------------

        if not result["document_metadata"]:

            result["warnings"].append(
                "No standard Word document metadata fields were found."
            )

        return result

    except Exception as error:

        # Handle invalid, damaged or unsupported documents.

        result["warnings"].append(
            f"Word document processing failed: {type(error).__name__}"
        )

        return result


# ==================================================
# END OF DOCX METADATA MODULE
# ==================================================
