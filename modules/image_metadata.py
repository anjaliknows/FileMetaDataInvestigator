
import exifread

from PIL import Image
from PIL import UnidentifiedImageError


# --------------------------------------------------
# STEP 1: CONVERT EXIF VALUES INTO READABLE TEXT
# --------------------------------------------------

def get_tag_text(tags, tag_name):

    tag = tags.get(tag_name)

    if tag is None:
        return None

    return str(tag).strip()


# --------------------------------------------------
# STEP 2: CONVERT GPS RATIONAL VALUES
# --------------------------------------------------

def ratio_to_float(value):

    numerator = getattr(value, "num", None)
    denominator = getattr(value, "den", None)

    if numerator is not None and denominator:
        return float(numerator) / float(denominator)

    return float(value)


def dms_to_decimal(gps_values, reference):

    if gps_values is None or len(gps_values) != 3:
        return None

    degrees = ratio_to_float(gps_values[0])
    minutes = ratio_to_float(gps_values[1])
    seconds = ratio_to_float(gps_values[2])

    decimal_value = (
        degrees + minutes / 60 + seconds / 3600
    )

    reference = str(reference).strip().upper()

    if reference in ("S", "W"):
        decimal_value *= -1

    return round(decimal_value, 6)


# --------------------------------------------------
# STEP 3: EXTRACT GPS INFORMATION
# --------------------------------------------------

def extract_gps_metadata(tags):

    gps_data = {}

    latitude_tag = tags.get("GPS GPSLatitude")
    longitude_tag = tags.get("GPS GPSLongitude")

    latitude_ref = get_tag_text(
        tags, "GPS GPSLatitudeRef"
    )

    longitude_ref = get_tag_text(
        tags, "GPS GPSLongitudeRef"
    )

    if latitude_tag and latitude_ref:

        latitude = dms_to_decimal(
            latitude_tag.values,
            latitude_ref
        )

        if latitude is not None:
            gps_data["Latitude"] = latitude

    if longitude_tag and longitude_ref:

        longitude = dms_to_decimal(
            longitude_tag.values,
            longitude_ref
        )

        if longitude is not None:
            gps_data["Longitude"] = longitude

    return gps_data


# --------------------------------------------------
# STEP 4: EXTRACT STANDARD EXIF INFORMATION
# --------------------------------------------------


def extract_exif_fields(tags):

    fields = {

        "Camera Make": ["Image Make", "EXIF Make"],

        "Camera Model": ["Image Model", "EXIF Model"],

        "Image Description": [
            "Image ImageDescription",
            "EXIF ImageDescription"
        ],

        "Artist": ["Image Artist", "EXIF Artist"],

        "Copyright": ["Image Copyright", "EXIF Copyright"],

        "Date Taken": [
            "EXIF DateTimeOriginal",
            "Image DateTimeOriginal"
        ],

        "Date Digitized": [
            "EXIF DateTimeDigitized",
            "Image DateTimeDigitized"
        ],

        "Date Modified": ["Image DateTime"],

        "Software": ["Image Software", "EXIF Software"],

        "Orientation": [
            "Image Orientation",
            "EXIF Orientation"
        ],

        "ISO": ["EXIF ISOSpeedRatings"],

        "Exposure Time": ["EXIF ExposureTime"],

        "F-Number": ["EXIF FNumber"],

        "Focal Length": ["EXIF FocalLength"],

    }

    extracted_data = {}

    for display_name, possible_tags in fields.items():

        for tag_name in possible_tags:

            value = get_tag_text(tags, tag_name)

            if value is not None:
                extracted_data[display_name] = value
                break

    return extracted_data

# --------------------------------------------------
# STEP 5: EXTRACT IMAGE PROPERTIES
# --------------------------------------------------

def extract_image_properties(file_path):

    with Image.open(file_path) as image:

        properties = {

            "Image Format": image.format,

            "Image Width": image.width,

            "Image Height": image.height,

            "Colour Mode": image.mode,

        }

        # Read selected textual metadata fields.
        info_fields = (
            "Description",
            "Software",
            "Author",
            "Copyright",
            "Comment",
            "Creation Time",
        )

        embedded_metadata = {}

        for field in info_fields:

            value = image.info.get(field)

            if isinstance(value, str) and value.strip():

                embedded_metadata[field] = value.strip()

        return properties, embedded_metadata


# --------------------------------------------------
# STEP 6: MAIN IMAGE METADATA FUNCTION
# --------------------------------------------------

def extract_image_metadata(file_path):

    result = {

        "readable": False,

        "image_properties": {},

        "exif_metadata": {},

        "gps_metadata": {},

        "embedded_metadata": {},

        "exif_available": False,

        "warnings": [],

    }

    try:

        # Get format, width, height and other properties.
        properties, embedded = extract_image_properties(
            file_path
        )

        result["image_properties"] = properties

        result["embedded_metadata"] = embedded

        # Read EXIF information.
        with open(file_path, "rb") as image_file:

            tags = exifread.process_file(
                image_file,
                details=False
            )

        result["exif_metadata"] = extract_exif_fields(
            tags
        )

        result["gps_metadata"] = extract_gps_metadata(
            tags
        )

        result["exif_available"] = bool(tags)

        result["readable"] = True

        if not tags:
            result["warnings"].append(
                "No EXIF metadata was found."
            )

        elif not result["exif_metadata"] and not result["gps_metadata"]:

            result["warnings"].append(
                "EXIF tags were present, but no selected fields were found."
            )

        return result

    except (UnidentifiedImageError, OSError, ValueError) as error:

        result["warnings"].append(
            f"Image could not be processed: {type(error).__name__}"
        )

        return result

    except Exception as error:

        result["warnings"].append(
            f"Metadata extraction encountered an error: {type(error).__name__}"
        )

        return result
