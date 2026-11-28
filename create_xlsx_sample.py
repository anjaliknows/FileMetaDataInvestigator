
import os

from datetime import datetime

from openpyxl import Workbook


# ==================================================
# CREATE A SYNTHETIC EXCEL WORKBOOK
# ==================================================

workbook = Workbook()

# Select the active worksheet
worksheet = workbook.active

worksheet.title = "Investigation Data"

# Add sample worksheet content
worksheet.append([
    "Case ID",
    "Filename",
    "File Type",
    "Investigation Status"
])

worksheet.append([
    "FMI-001",
    "sample_image.jpg",
    "JPEG",
    "Under Review"
])

worksheet.append([
    "FMI-002",
    "sample_document.pdf",
    "PDF",
    "Completed"
])


# ==================================================
# ADD SYNTHETIC WORKBOOK METADATA
# ==================================================

properties = workbook.properties

properties.title = "FMI Synthetic XLSX Test"

properties.subject = "Excel Metadata Extraction Validation"

properties.creator = "FMI Test Author"

properties.description = (
    "Synthetic Excel workbook for testing only"
)

properties.keywords = (
    "Digital Forensics, Excel, Metadata, Testing"
)

properties.category = "Test Workbook"

properties.lastModifiedBy = "FMI Test Editor"

properties.revision = 4

properties.identifier = "FMI-XLSX-TEST-001"

properties.language = "en-US"

properties.contentStatus = "Draft"

properties.version = "1.0"

properties.created = datetime(
    2026, 11, 20, 10, 30, 0
)

properties.modified = datetime(
    2026, 11, 23, 16, 45, 0
)


# ==================================================
# SAVE THE TEST WORKBOOK
# ==================================================

os.makedirs("test_files", exist_ok=True)

output_path = "test_files/xlsx_sample.xlsx"

workbook.save(output_path)

workbook.close()

print("Synthetic XLSX test workbook created successfully.")

print("Saved location:", output_path)
