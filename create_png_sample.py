
import os

from PIL import Image
from PIL.PngImagePlugin import PngInfo


# ==================================================
# STEP 1: CREATE A TEST IMAGE
# ==================================================

image = Image.new(
    "RGBA",
    (800, 600),
    (40, 110, 190, 255)
)


# ==================================================
# STEP 2: ADD PNG TEXT METADATA
# ==================================================

png_info = PngInfo()

png_info.add_text(
    "Title",
    "FMI Synthetic PNG Test"
)

png_info.add_text(
    "Author",
    "FMI Test Author"
)

png_info.add_text(
    "Description",
    "Synthetic PNG image for metadata testing"
)

png_info.add_text(
    "Software",
    "File Metadata Investigator"
)

png_info.add_text(
    "Comment",
    "Created for PNG metadata extraction validation"
)

png_info.add_text(
    "Keywords",
    "Digital Forensics, PNG, Metadata, Testing"
)


# ==================================================
# STEP 3: ADD SYNTHETIC EXIF DATA
# ==================================================

exif = Image.Exif()

# Camera manufacturer
exif[271] = "FMI Test Manufacturer"

# Camera model
exif[272] = "FMI Synthetic PNG Camera"

# Software information
exif[305] = "File Metadata Investigator"

# Date and time original
exif[36867] = "2026:11:29 10:30:00"

# Artist
exif[315] = "FMI Test Artist"


# ==================================================
# STEP 4: CREATE OUTPUT DIRECTORY
# ==================================================

os.makedirs(
    "test_files",
    exist_ok=True
)


# ==================================================
# STEP 5: SAVE PNG IMAGE
# ==================================================

output_path = "test_files/png_sample.png"

image.save(
    output_path,
    format="PNG",
    pnginfo=png_info,
    exif=exif,
    dpi=(96, 96),
    compress_level=6
)

image.close()


# ==================================================
# STEP 6: CONFIRM CREATION
# ==================================================

print("Synthetic PNG test image created successfully.")

print("Saved location:", output_path)

