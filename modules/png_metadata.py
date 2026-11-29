
import os
import struct

from PIL import Image, ExifTags


# ==================================================
# STEP 1: PNG FILE CONSTANTS
# ==================================================

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

COLOR_TYPES = {
    0: "Grayscale",
    2: "Truecolor RGB",
    3: "Indexed Color",
    4: "Grayscale with Alpha",
    6: "Truecolor RGBA"
}

COMPRESSION_METHODS = {
    0: "DEFLATE"
}

FILTER_METHODS = {
    0: "Adaptive Filtering"
}

INTERLACE_METHODS = {
    0: "No Interlacing",
    1: "Adam7 Interlacing"
}


# ==================================================
# STEP 2: READ PNG IHDR INFORMATION
# ==================================================

def read_png_header(file_path):
    """
    Read the PNG IHDR chunk.

    The IHDR chunk stores:
    - Image width
    - Image height
    - Bit depth
    - Colour type
    - Compression method
    - Filter method
    - Interlace method
    """

    try:

        with open(file_path, "rb") as file:

            header = file.read(29)

        if len(header) != 29:
            return {}

        if header[:8] != PNG_SIGNATURE:
            return {}

        chunk_length = int.from_bytes(
            header[8:12],
            byteorder="big"
        )

        chunk_type = header[12:16]

        if chunk_length != 13 or chunk_type != b"IHDR":
            return {}

        (
            width,
            height,
            bit_depth,
            color_type,
            compression,
            filter_method,
            interlace
        ) = struct.unpack(
            ">IIBBBBB",
            header[16:29]
        )

        return {

            "Width": width,

            "Height": height,

            "Bit Depth": bit_depth,

            "PNG Colour Type": COLOR_TYPES.get(
                color_type,
                f"Unknown ({color_type})"
            ),

            "Compression Method": COMPRESSION_METHODS.get(
                compression,
                f"Unknown ({compression})"
            ),

            "Filter Method": FILTER_METHODS.get(
                filter_method,
                f"Unknown ({filter_method})"
            ),

            "Interlace Method": INTERLACE_METHODS.get(
                interlace,
                f"Unknown ({interlace})"
            )

        }

    except (OSError, struct.error):

        return {}


# ==================================================
# STEP 3: CONVERT METADATA VALUES
# ==================================================

def format_metadata_value(value):
    """
    Convert metadata values into readable strings.
    """

    if value is None:
        return None

    if isinstance(value, bytes):

        return f"Binary data ({len(value)} bytes)"

    if isinstance(value, (tuple, list)):

        return ", ".join(
            str(item) for item in value
        )

    return str(value)


# ==================================================
# STEP 4: EXTRACT EXIF METADATA
# ==================================================

def extract_png_exif(image):
    """
    Extract EXIF metadata if available.
    """

    exif_metadata = {}

    gps_metadata = {}

    try:

        # Pillow requires image.load() before
        # PNG EXIF data is guaranteed to be available.

        image.load()

        exif = image.getexif()

        if not exif:
            return exif_metadata, gps_metadata

        # ------------------------------------------
        # GENERAL EXIF INFORMATION
        # ------------------------------------------

        for tag_id, value in exif.items():

            tag_name = ExifTags.TAGS.get(
                tag_id,
                str(tag_id)
            )

            exif_metadata[tag_name] = (
                format_metadata_value(value)
            )

        # ------------------------------------------
        # GPS INFORMATION
        # ------------------------------------------

        gps_ifd = getattr(
            ExifTags.IFD,
            "GPSInfo",
            0x8825
        )

        try:

            gps_info = exif.get_ifd(gps_ifd)

            for tag_id, value in gps_info.items():

                tag_name = ExifTags.GPSTAGS.get(
                    tag_id,
                    str(tag_id)
                )

                gps_metadata[tag_name] = (
                    format_metadata_value(value)
                )

            # Convert GPS coordinates to decimal degrees
            latitude = gps_info.get(2)
            latitude_ref = gps_info.get(1)

            longitude = gps_info.get(4)
            longitude_ref = gps_info.get(3)

            def convert_dms(values, reference):

                if values is None or len(values) != 3:
                    return None

                degrees, minutes, seconds = [
                    float(value) for value in values
                ]

                decimal = (
                    degrees +
                    minutes / 60 +
                    seconds / 3600
                )

                if reference in ("S", "W"):
                    decimal = -decimal

                return round(decimal, 7)

            if latitude:

                gps_metadata["Latitude Decimal"] = (
                    convert_dms(latitude, latitude_ref)
                )

            if longitude:

                gps_metadata["Longitude Decimal"] = (
                    convert_dms(longitude, longitude_ref)
                )

        except (KeyError, AttributeError, TypeError, ValueError):

            pass

        return exif_metadata, gps_metadata

    except Exception:

        return exif_metadata, gps_metadata


# ==================================================
# STEP 5: EXTRACT PNG METADATA
# ==================================================

def extract_png_metadata(file_path):
    """
    Extract PNG image properties, text metadata,
    PNG properties, EXIF information and GPS data.
    """

    result = {

        "readable": False,

        "image_properties": {},

        "png_properties": {},

        "text_metadata": {},

        "exif_metadata": {},

        "gps_metadata": {},

        "warnings": []

    }

    try:

        # ------------------------------------------
        # OPEN PNG IMAGE
        # ------------------------------------------

        with Image.open(file_path) as image:

            if image.format != "PNG":

                result["warnings"].append(
                    "The uploaded file is not a valid PNG image."
                )

                return result

            # Load the actual image data
            image.load()

            # --------------------------------------
            # IMAGE PROPERTIES
            # --------------------------------------

            result["image_properties"] = {

                "Image Format": image.format,

                "Image Width": image.width,

                "Image Height": image.height,

                "Colour Mode": image.mode,

                "Colour Bands": ", ".join(image.getbands()),

                "Frame Count": getattr(
                    image,
                    "n_frames",
                    1
                ),

                "Transparency Available": (
                    "Yes"
                    if (
                        "A" in image.getbands()
                        or "transparency" in image.info
                    )
                    else "No"
                ),

                "File Size": (
                    f"{os.path.getsize(file_path)} bytes"
                )

            }

            # --------------------------------------
            # PNG HEADER PROPERTIES
            # --------------------------------------

            result["png_properties"] = read_png_header(
                file_path
            )

            # --------------------------------------
            # PNG ANCILLARY INFORMATION
            # --------------------------------------

            png_info = image.info

            info_fields = {

                "gamma": "Gamma",

                "srgb": "sRGB Rendering Intent",

                "chromaticity": "Chromaticity",

                "dpi": "Resolution (DPI)",

                "aspect": "Pixel Aspect Ratio",

                "transparency": "Transparency Information"

            }

            for key, display_name in info_fields.items():

                if key in png_info:

                    result["png_properties"][display_name] = (
                        format_metadata_value(png_info[key])
                    )

            # ICC profile
            if "icc_profile" in png_info:

                profile = png_info["icc_profile"]

                result["png_properties"]["ICC Profile"] = (
                    f"Available ({len(profile)} bytes)"
                )

            # XMP metadata
            if "xmp" in png_info:

                xmp_data = png_info["xmp"]

                result["png_properties"]["XMP Metadata"] = (
                    f"Available ({len(xmp_data)} bytes)"
                    if isinstance(xmp_data, bytes)
                    else "Available"
                )

            # --------------------------------------
            # TEXT METADATA
            # --------------------------------------

            text_info = getattr(
                image,
                "text",
                {}
            )

            for key, value in text_info.items():

                result["text_metadata"][key] = (
                    format_metadata_value(value)
                )

            # --------------------------------------
            # EXIF METADATA
            # --------------------------------------

            exif_metadata, gps_metadata = (
                extract_png_exif(image)
            )

            result["exif_metadata"] = exif_metadata

            result["gps_metadata"] = gps_metadata

            # --------------------------------------
            # MARK IMAGE AS READABLE
            # --------------------------------------

            result["readable"] = True

            # --------------------------------------
            # CHECK MISSING METADATA
            # --------------------------------------

            if not result["text_metadata"]:

                result["warnings"].append(
                    "No embedded PNG text metadata was found."
                )

            if not result["exif_metadata"]:

                result["warnings"].append(
                    "No EXIF metadata was found."
                )

            if (
                not result["text_metadata"]
                and not result["exif_metadata"]
            ):

                result["warnings"].append(
                    "Only basic PNG image properties are available."
                )

            return result

    except Exception as error:

        result["warnings"].append(
            f"PNG processing failed: {type(error).__name__}"
        )

        return result


# ==================================================
# END OF PNG METADATA MODULE
# ==================================================
