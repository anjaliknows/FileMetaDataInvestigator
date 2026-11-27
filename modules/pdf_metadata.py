
import re
from datetime import datetime, timedelta, timezone

from pypdf import PdfReader


# ==================================================
# STEP 1: FORMAT PDF DATE VALUES
# ==================================================

def format_pdf_date(value):
    """
    Convert PDF-standard dates into readable dates.

    Example:
    D:20260718174350+05'30'

    Output:
    18 July 2026, 17:43:50 (UTC+05:30)
    """

    if value is None:
        return None

    # Handle datetime objects returned by PyPDF
    if isinstance(value, datetime):

        formatted = value.strftime(
            "%d %B %Y, %H:%M:%S"
        )

        if value.tzinfo is not None and value.utcoffset() is not None:

            offset = value.strftime("%z")

            offset = offset[:3] + ":" + offset[3:]

            return f"{formatted} (UTC{offset})"

        return formatted + " (timezone not specified)"

    raw_date = str(value).strip()

    # PDF date format:
    # D:YYYYMMDDHHmmSS+HH'mm'

    pattern = (
        r"^D:(\d{4})(\d{2})?(\d{2})?"
        r"(\d{2})?(\d{2})?(\d{2})?"
        r"(Z|[+-]\d{2}(?:'?\d{2}'?)?)?$"
    )

    match = re.fullmatch(pattern, raw_date)

    if not match:
        return raw_date

    year = int(match.group(1))

    month_value = match.group(2)
    day_value = match.group(3)

    hour_value = match.group(4)
    minute_value = match.group(5)
    second_value = match.group(6)

    timezone_value = match.group(7)

    # Do not invent missing month or day information
    if month_value is None or day_value is None:
        return raw_date

    month = int(month_value)
    day = int(day_value)

    hour = int(hour_value or 0)
    minute = int(minute_value or 0)
    second = int(second_value or 0)

    tz = None

    # Handle UTC timezone
    if timezone_value == "Z":

        tz = timezone.utc

    # Handle positive or negative UTC offsets
    elif timezone_value:

        digits = re.sub(r"\D", "", timezone_value)

        offset_hours = int(digits[:2])

        offset_minutes = (
            int(digits[2:4])
            if len(digits) >= 4
            else 0
        )

        if offset_hours > 23 or offset_minutes > 59:
            return raw_date

        offset = timedelta(
            hours=offset_hours,
            minutes=offset_minutes
        )

        if timezone_value.startswith("-"):
            offset = -offset

        tz = timezone(offset)

    try:

        parsed_date = datetime(
            year,
            month,
            day,
            hour,
            minute,
            second,
            tzinfo=tz
        )

        formatted = parsed_date.strftime(
            "%d %B %Y"
        )

        # Display only the time components supplied
        time_parts = []

        if hour_value is not None:
            time_parts.append(f"{hour:02d}")

        if minute_value is not None:
            time_parts.append(f"{minute:02d}")

        if second_value is not None:
            time_parts.append(f"{second:02d}")

        if time_parts:
            formatted += ", " + ":".join(time_parts)

        # Display timezone when available
        if timezone_value == "Z":

            formatted += " (UTC)"

        elif timezone_value:

            offset_text = parsed_date.strftime("%z")

            offset_text = (
                offset_text[:3] + ":" + offset_text[3:]
            )

            formatted += f" (UTC{offset_text})"

        else:

            formatted += " (timezone not specified)"

        return formatted

    except ValueError:

        # Preserve original data if date is invalid
        return raw_date


# ==================================================
# STEP 2: EXTRACT PDF METADATA
# ==================================================

def extract_pdf_metadata(file_path):

    result = {

        "readable": False,

        "is_encrypted": False,

        "pdf_version": None,

        "page_count": None,

        "pdf_metadata": {},

        "warnings": []

    }

    try:

        # Open PDF document
        reader = PdfReader(
            file_path,
            strict=False
        )

        # Check PDF encryption
        if reader.is_encrypted:

            result["is_encrypted"] = True

            result["warnings"].append(
                "This PDF is encrypted. "
                "Metadata extraction requires authorised access."
            )

            return result

        # Extract PDF version
        result["pdf_version"] = reader.pdf_header

        # Extract page count
        result["page_count"] = len(reader.pages)

        # Read PDF document information
        metadata = reader.metadata

        # Map PDF property names to readable labels
        fields = {

            "Title": "/Title",

            "Author": "/Author",

            "Subject": "/Subject",

            "Creator": "/Creator",

            "Producer": "/Producer",

            "Creation Date": "/CreationDate",

            "Modification Date": "/ModDate",

            "Keywords": "/Keywords",

            "Language": "/Lang"

        }

        # Extract available metadata
        if metadata:

            for display_name, pdf_field in fields.items():

                value = metadata.get(pdf_field)

                if value is not None:

                    # Format PDF date fields
                    if display_name in (
                        "Creation Date",
                        "Modification Date"
                    ):

                        value = format_pdf_date(value)

                    else:

                        value = str(value)

                    result["pdf_metadata"][display_name] = value

        # Mark PDF as successfully processed
        result["readable"] = True

        # Check for missing metadata
        if not result["pdf_metadata"]:

            result["warnings"].append(
                "No standard document metadata fields were found."
            )

        return result

    except Exception as error:

        result["warnings"].append(
            f"PDF processing failed: {type(error).__name__}"
        )

        return result


# ==================================================
# END OF PDF METADATA MODULE
# ==================================================
