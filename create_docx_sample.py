
import os

from datetime import datetime

from docx import Document


# ==================================================
# CREATE A SYNTHETIC WORD DOCUMENT
# ==================================================

# Create a new Word document.
document = Document()

# Add sample content.
document.add_heading(
    "File Metadata Investigator - DOCX Test",
    level=1
)

document.add_paragraph(
    "This is a synthetic Word document created "
    "to test the DOCX metadata extraction module."
)

# ==================================================
# ADD SYNTHETIC DOCUMENT METADATA
# ==================================================

properties = document.core_properties

properties.title = "FMI Synthetic DOCX Test"

properties.subject = "Metadata Extraction Validation"

properties.author = "FMI Test Author"

properties.keywords = "Digital Forensics, Metadata, Testing"

properties.comments = "Synthetic document for testing only"

properties.category = "Test Document"

properties.last_modified_by = "FMI Test Editor"

properties.revision = 3

properties.identifier = "FMI-DOCX-TEST-001"

properties.language = "en-US"

properties.content_status = "Draft"

properties.version = "1.0"

properties.created = datetime(
    2026, 11, 20, 10, 30, 0
)

properties.modified = datetime(
    2026, 11, 22, 15, 45, 0
)

# ==================================================
# SAVE THE TEST DOCUMENT
# ==================================================

os.makedirs("test_files", exist_ok=True)

output_path = "test_files/docx_sample.docx"

document.save(output_path)

print("Synthetic DOCX test document created successfully.")

print("Saved location:", output_path)
