from pypdf import PdfReader
from docx import Document
import pandas as pd
from bs4 import BeautifulSoup
import json
import pytesseract
from pdf2image import convert_from_path
from PIL import Image
import os


def load_image(filepath):
    img = Image.open(filepath)
    text = pytesseract.image_to_string(img)
    return [{"page_number": None, "text": text}]


def load_json(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    text_blocks = []

    def recursive_parse(obj, prefix=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                recursive_parse(v, prefix + str(k) + ": ")
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                recursive_parse(item, prefix + f"[{i}] ")
        else:
            text_blocks.append({"page_number": None, "text": f"{prefix}{obj}"})

    recursive_parse(data)
    return text_blocks


def load_md(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    return [{"page_number": None, "text": text}]


def load_html(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")
    text = soup.get_text(separator="\n").strip()
    return [{"page_number": None, "text": text}]


def load_xlsx(filepath):
    text_blocks = []
    xls = pd.ExcelFile(filepath)
    for sheet_name in xls.sheet_names:
        sheet_df = pd.read_excel(xls, sheet_name=sheet_name)
        for _, row in sheet_df.iterrows():
            row_text = " | ".join(f"{k}: {v}" for k, v in row.items() if pd.notna(v))
            text_blocks.append({"page_number": None, "text": row_text})
    return text_blocks


def load_csv(filepath):
    df = pd.read_csv(filepath)
    text_blocks = []
    for _, row in df.iterrows():
        row_text = " | ".join(f"{k}: {v}" for k, v in row.items() if pd.notna(v))
        text_blocks.append({"page_number": None, "text": row_text})
    return text_blocks


def load_txt(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return [{"page_number": None, "text": f.read()}]


def load_pdf(filepath, use_ocr=True, poppler_path=None):
    pages = []
    reader = PdfReader(filepath)

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""

        if use_ocr and not text.strip():
            try:
                images = convert_from_path(
                    filepath,
                    first_page=i + 1,
                    last_page=i + 1,
                    poppler_path=poppler_path
                )
                ocr_text = ""
                for img in images:
                    ocr_text += pytesseract.image_to_string(img)
                text = ocr_text
            except Exception as e:
                print(f"⚠ OCR failed on page {i+1}: {e}")

        pages.append({"page_number": i + 1, "text": text})

    return pages


def load_docx(filepath):
    doc = Document(filepath)
    content_blocks = []

    # Paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            content_blocks.append(para.text.strip())

    # Tables
    for table in doc.tables:
        for row in table.rows:
            row_text = []
            for cell in row.cells:
                cell_text = extract_cell_text(cell)
                if cell_text:
                    row_text.append(cell_text)
            if row_text:
                content_blocks.append(" | ".join(row_text))

    # Headers & Footers
    for section in doc.sections:
        for para in section.header.paragraphs:
            if para.text.strip():
                content_blocks.append("[Header] " + para.text.strip())
        for para in section.footer.paragraphs:
            if para.text.strip():
                content_blocks.append("[Footer] " + para.text.strip())

    full_text = "\n".join(content_blocks)
    return [{"page_number": None, "text": full_text}]


def extract_cell_text(cell):
    texts = []
    for para in cell.paragraphs:
        if para.text.strip():
            texts.append(para.text.strip())
    for table in cell.tables:
        for row in table.rows:
            row_text = []
            for c in row.cells:
                nested = extract_cell_text(c)
                if nested:
                    row_text.append(nested)
            if row_text:
                texts.append(" | ".join(row_text))
    return " | ".join(texts)