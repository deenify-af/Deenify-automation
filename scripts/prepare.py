import openpyxl

FILE = "data/Sahih-al-Bukhari-Hadiths.xlsx"

workbook = openpyxl.load_workbook(FILE, read_only=True)

print("DEENIFY database loaded successfully!")

for sheet in workbook.worksheets:
    print(sheet.title, sheet.max_row, sheet.max_column)
