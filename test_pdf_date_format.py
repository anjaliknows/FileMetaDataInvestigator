from modules.pdf_metadata import format_pdf_date

sample_date = "D:20260718174350+05'30'"

print("Original PDF date:", sample_date)

print("Formatted date:", format_pdf_date(sample_date))