
import os
import mimetypes
import zipfile


# --------------------------------------------------
# STEP 1: FORMAT AND EXTENSION DEFINITIONS
# --------------------------------------------------

FORMAT_EXTENSIONS = {
    "JPEG image": [".jpg", ".jpeg"],
    "PNG image": [".png"],
    "PDF document": [".pdf"],
    "DOCX document": [".docx"],
    "XLSX spreadsheet": [".xlsx"],
    "ZIP archive": [".zip"],
    "GIF image": [".gif"],
    "BMP image": [".bmp"],
    "TIFF image": [".tif", ".tiff"],
}


# --------------------------------------------------
# STEP 2: IDENTIFY ZIP-BASED OFFICE DOCUMENTS
# --------------------------------------------------

def identify_zip_container(file_path):

    try:
        with zipfile.ZipFile(file_path, "r") as archive:

            names = set(archive.namelist())

            # Word document
            if (
                "[Content_Types].xml" in names
                and "word/document.xml" in names
            ):
                return (
                    "DOCX document",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                )

            # Excel spreadsheet
            if (
                "[Content_Types].xml" in names
                and "xl/workbook.xml" in names
            ):
                return (
                    "XLSX spreadsheet",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

    except (zipfile.BadZipFile, OSError, ValueError):
        pass

    return None, None


# --------------------------------------------------
# STEP 3: IDENTIFY FILE USING MAGIC BYTES
# --------------------------------------------------

def identify_by_signature(file_path):

    with open(file_path, "rb") as file:
        header = file.read(8192)

    if not header:
        return "Empty file", "application/x-empty"

    # JPEG
    if header.startswith(b"\xff\xd8\xff"):
        return "JPEG image", "image/jpeg"

    # PNG
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG image", "image/png"

    # PDF
    if b"%PDF-" in header[:1024]:
        return "PDF document", "application/pdf"

    # GIF
    if header.startswith((b"GIF87a", b"GIF89a")):
        return "GIF image", "image/gif"

    # BMP
    if header.startswith(b"BM"):
        return "BMP image", "image/bmp"

    # TIFF
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return "TIFF image", "image/tiff"

    # ZIP-based formats
    if header.startswith(
        (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
    ):

        office_format, office_mime = identify_zip_container(file_path)

        if office_format:
            return office_format, office_mime

        return "ZIP archive", "application/zip"

    return None, None


# --------------------------------------------------
# STEP 4: USE LIBMAGIC AS AN ADDITIONAL METHOD
# --------------------------------------------------

def identify_using_magic(file_path):

    try:
        import magic

        mime_type = magic.from_file(file_path, mime=True)

        if mime_type:
            return mime_type

    except (ImportError, Exception):
        pass

    return None


# --------------------------------------------------
# STEP 5: CONVERT MIME TYPE TO READABLE FORMAT
# --------------------------------------------------

def format_from_mime(mime_type):

    mime_formats = {
        "image/jpeg": "JPEG image",
        "image/png": "PNG image",
        "application/pdf": "PDF document",
        "image/gif": "GIF image",
        "image/bmp": "BMP image",
        "image/tiff": "TIFF image",
        "application/zip": "ZIP archive",
        "text/plain": "Text file",
    }

    return mime_formats.get(mime_type, "Unknown format")


# --------------------------------------------------
# STEP 6: MAIN IDENTIFICATION FUNCTION
# --------------------------------------------------

def identify_file(file_path, original_filename):

    file_extension = os.path.splitext(
        original_filename
    )[1].lower()

    file_size = os.path.getsize(file_path)

    # Claimed MIME is inferred from the filename extension.
    claimed_mime, _ = mimetypes.guess_type(original_filename)

    # First examine the file signature.
    actual_format, actual_mime = identify_by_signature(file_path)

    detection_method = "File signature inspection"

    # Use libmagic if the signature did not identify the file.
    if actual_format is None:

        magic_mime = identify_using_magic(file_path)

        if magic_mime:

            actual_mime = magic_mime
            actual_format = format_from_mime(magic_mime)

            detection_method = "Libmagic identification"

        else:

            actual_format = "Unknown / unsupported format"
            actual_mime = "application/octet-stream"

            detection_method = "Unable to determine"

    # Compare actual format with filename extension.
    valid_extensions = FORMAT_EXTENSIONS.get(actual_format)

    if actual_format == "Empty file":
        extension_matches = None
        status = "Empty file"

    elif valid_extensions is not None:

        extension_matches = file_extension in valid_extensions

        if extension_matches:
            status = "Extension matches identified format"
        else:
            status = "Extension mismatch detected"

    else:
        extension_matches = None
        status = "Format not verified against extension"

    # Return results to Flask.
    return {

        "filename": original_filename,

        "file_extension": file_extension or "No extension",

        "file_size": file_size,

        "file_size_kb": round(file_size / 1024, 2),

        "claimed_mime": claimed_mime or "Not available",

        "actual_format": actual_format,

        "actual_mime": actual_mime,

        "extension_matches": extension_matches,

        "status": status,

        "detection_method": detection_method

    }
