
from PIL import Image

# Create a sample image
image = Image.new(
    "RGB",
    (800, 600),
    color=(120, 160, 200)
)

# Create sample EXIF information
exif = Image.Exif()

exif[0x010F] = "FMI Test Manufacturer"
exif[0x0110] = "FMI Synthetic Camera"
exif[0x0131] = "File Metadata Investigator"
exif[0x9003] = "2026:11:12 14:30:00"

# Save image with embedded EXIF information
image.save(
    "test_files/exif_sample.jpg",
    exif=exif
)

print("Synthetic EXIF test image created successfully.")
