
from fastapi import FastAPI, UploadFile, File, HTTPException
import pymupdf as fitz
import io
import csv
import pandas as pd
from io import BytesIO
from fastapi.middleware.cors import CORSMiddleware
import pytesseract
from PIL import Image, ImageEnhance, ImageOps
import re
from database import engine, Base
import models
import json

from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db
from models import Document

# Initialize database tables
Base.metadata.create_all(bind=engine)

import os

pytesseract.pytesseract.tesseract_cmd = os.getenv(
    "TESSERACT_CMD",
    "tesseract"
)

# Create the FastAPI application
app = FastAPI(
    title="AI Document Intelligence System",
    description="An AI-powered business document processing application",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# OCR HELPER FUNCTIONS
# ==========================================


def extract_text_from_image(image):
    """
    Extract cleaner text from images using OCR preprocessing.
    """
    try:
        # 1. Convert to grayscale
        image = ImageOps.grayscale(image)

        # 2. Increase image resolution
        image = image.resize(
            (image.width * 3, image.height * 3),
            Image.Resampling.LANCZOS
        )

        # 3. Improve contrast
        image = ImageOps.autocontrast(image)

        # 4. Improve sharpness
        image = ImageEnhance.Sharpness(image).enhance(2)

        # 5. Apply thresholding
        image = image.point(
            lambda pixel: 255 if pixel > 160 else 0
        )

        # 6. Perform OCR
        config = "--oem 3 --psm 6"

        text = pytesseract.image_to_string(
            image,
            lang="eng",
            config=config
        )

        return text.strip()

    except Exception as e:
        raise Exception(f"Image OCR failed: {str(e)}")




def extract_text_from_scanned_pdf(pdf_bytes):
    """
    Extract native PDF text and OCR text from embedded images.
    """
    try:
        pdf_document = fitz.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        extracted_pages = []

        for page_number, page in enumerate(pdf_document):

            # Extract normal selectable text
            native_text = page.get_text("text").strip()

            image_texts = []

            # Extract embedded images
            image_list = page.get_images(full=True)

            for image_info in image_list:
                xref = image_info[0]

                try:
                    base_image = pdf_document.extract_image(xref)

                    image_bytes = base_image["image"]

                    image = Image.open(
                        BytesIO(image_bytes)
                    )

                    # Apply OCR to the embedded image
                    ocr_text = extract_text_from_image(image)

                    if ocr_text:
                        image_texts.append(ocr_text)

                except Exception as image_error:
                    print(f"Image extraction error: {image_error}")

            # If the page has no native text,
            # OCR the entire page as a fallback
            if not native_text and not image_texts:

                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2)
                )

                image = Image.open(
                    BytesIO(pix.tobytes("png"))
                )

                native_text = extract_text_from_image(image)

            # Combine extracted content
            combined_text = native_text

            if image_texts:
                combined_text += "\n\n[Embedded Image Text]\n"
                combined_text += "\n\n".join(image_texts)

            extracted_pages.append({
                "page": page_number + 1,
                "text": combined_text,
                "images_found": len(image_list),
                "images_processed": len(image_texts)
            })

        pdf_document.close()

        return extracted_pages

    except Exception as e:
        raise Exception(f"PDF processing failed: {str(e)}")


# ==========================================
# DOCUMENT CLASSIFICATION
# ==========================================


def classify_document(text):

    text = text.lower()

    categories = {
        "Invoice": [
            "invoice", "invoice number",
            "total payable", "payment due",
            "amount due", "billing",
            "subtotal", "tax"
        ],

        "Academic Document": [
            "assignment", "university",
            "student id", "course name",
            "semester", "faculty",
            "academic transcript", "grade"
        ],

        "Resume": [
            "curriculum vitae", "resume",
            "work experience", "education",
            "professional skills", "career objective",
            "employment history"
        ],

        "Legal Document": [
            "agreement", "contract",
            "terms and conditions",
            "hereby", "legal",
            "party of the first part",
            "signature"
        ],

        "Business Report": [
            "executive summary",
            "business report", "revenue",
            "profit", "quarterly report",
            "financial performance"
        ],

        "Receipt": [
            "receipt", "transaction id",
            "paid amount", "cash payment",
            "payment received"
        ],

        "Bank Statement": [
            "bank statement", "account number",
            "opening balance", "closing balance",
            "debit", "credit",
            "transaction history"
        ],

        "Purchase Order": [
            "purchase order", "po number",
            "supplier", "quantity ordered",
            "delivery date", "unit price"
        ],

        "Business Letter": [
            "dear sir", "dear madam",
            "to whom it may concern",
            "sincerely", "regards",
            "subject:"
        ]
    }

    scores = {}

    for category, keywords in categories.items():

        score = sum(
            1 for keyword in keywords
            if keyword in text
        )

        scores[category] = score

    highest_score = max(scores.values())

    if highest_score == 0:
        return "Unknown"

    # Identify categories with the highest score
    best_categories = [
        category
        for category, score in scores.items()
        if score == highest_score
    ]

    # Avoid uncertain classification when scores are tied
    if len(best_categories) > 1:
        return "Unknown"

    return best_categories[0]


# ==========================================
# INFORMATION EXTRACTION
# ==========================================



def extract_information(text, document_type):

    if document_type != "Invoice":
        return {}

    # Normalize text while preserving line boundaries.
    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in text.splitlines()
        if line.strip()
    ]

    date_pattern = (
        r"(?:"
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
        r"|"
        r"[A-Za-z]+\s+\d{1,2},?\s+\d{4}"
        r"|"
        r"\d{1,2}\s+[A-Za-z]+\s+\d{4}"
        r")"
    )

    def first_match(pattern):
        for line in lines:
            match = re.search(pattern, line, re.IGNORECASE)

            if match:
                return match.group(1).strip()

        return None

    # Invoice identification.
    invoice_number = first_match(
        r"\binvoice\s*(?:no\.?|number|#)"
        r"\s*[:#-]?\s*([A-Z0-9][A-Z0-9./_-]*)"
    )

    # Prefer Invoice Date over generic Date or Order Date.
    invoice_date = first_match(
        r"\binvoice\s*date\s*[:#-]?\s*("
        + date_pattern + r")"
    )

    if not invoice_date:
        invoice_date = first_match(
            r"^\s*date\s*[:#-]?\s*("
            + date_pattern + r")"
        )

    due_date = first_match(
        r"\b(?:due\s*date|payment\s*due)"
        r"\s*[:#-]?\s*(" + date_pattern + r")"
    )

    order_number = first_match(
        r"\border\s*(?:no\.?|number|#)"
        r"\s*[:#-]?\s*([A-Z0-9][A-Z0-9./_-]*)"
    )

    # Match currency amounts without mistaking percentages for money.
    currency_amount = re.compile(
        r"(?<![A-Z0-9])(?:BDT|Tk\.?|৳|\$)"
        r"\s*[-−]?\s*(\d[\d,]*(?:\.\d{1,2})?)",
        re.IGNORECASE
    )

    plain_amount = re.compile(
        r"(?<![\w.])[-−]?\s*"
        r"(\d[\d,]*\.\d{2})(?!\s*%)"
    )

    def amount_near_label(label_pattern, search_ahead=2):

        for i, line in enumerate(lines):

            if not re.search(
                label_pattern,
                line,
                re.IGNORECASE
            ):
                continue

            # Never interpret a Tax ID as a tax amount.
            if re.search(r"\btax\s*id\b", line, re.IGNORECASE):
                continue

            nearby_lines = lines[i:i + search_ahead + 1]

            # Prefer amounts explicitly marked with currency.
            for candidate in nearby_lines:

                matches = list(
                    currency_amount.finditer(candidate)
                )

                if matches:
                    return matches[-1].group(1)

            # Fallback for amounts without currency symbols.
            for candidate in nearby_lines:

                candidate = re.sub(
                    r"\b\d+(?:\.\d+)?\s*%",
                    "",
                    candidate
                )

                matches = list(
                    plain_amount.finditer(candidate)
                )

                if matches:
                    return matches[-1].group(1).strip()

        return None

    # Financial summary.
    subtotal = amount_near_label(
        r"\bsub\s*total\b"
    )

    discount = amount_near_label(
        r"\bdiscount\b"
    )

    shipping = amount_near_label(
        r"\bshipping\b"
    )

    # Extract individual tax/VAT entries.
    tax_breakdown = []

    for i, line in enumerate(lines):

        if not re.search(
            r"\b(?:tax|vat)\b",
            line,
            re.IGNORECASE
        ):
            continue

        if re.search(
            r"\btax\s*id\b",
            line,
            re.IGNORECASE
        ):
            continue

        amount = None

        for candidate in lines[i:i + 3]:

            matches = list(
                currency_amount.finditer(candidate)
            )

            if matches:
                amount = matches[-1].group(1)
                break

        if not amount:
            continue

        rate_match = re.search(
            r"(\d+(?:\.\d+)?)\s*%",
            line
        )

        label = re.sub(
            r"\s+",
            " ",
            re.sub(
                r"(?:BDT|Tk\.?|৳|\$).*",
                "",
                line,
                flags=re.IGNORECASE
            )
        ).strip(" :-")

        tax_breakdown.append({
            "label": label,
            "rate": (
                rate_match.group(1) + "%"
                if rate_match else None
            ),
            "amount": amount
        })

    # Calculate the combined tax amount.
    if tax_breakdown:

        total_tax = sum(
            float(item["amount"].replace(",", ""))
            for item in tax_breakdown
        )

        tax_amount = f"{total_tax:,.2f}"

    else:
        tax_amount = amount_near_label(
            r"\btax\b"
        )

    tax_rates = list(dict.fromkeys(
        item["rate"]
        for item in tax_breakdown
        if item["rate"]
    ))

    tax_rate = (
        ", ".join(tax_rates)
        if tax_rates else None
    )

    # Extract invoice total separately from balance due.
    total_amount = amount_near_label(
        r"^(?:grand\s+total|total(?:\s+"
        r"(?:amount|payable|due))?|amount\s+due|"
        r"net\s+payable|invoice\s+total)\b"
    )

    balance_due = amount_near_label(
        r"^balance\s+due\b"
    )

    extracted_data = {
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "due_date": due_date,
        "order_number": order_number,
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "tax_rate": tax_rate,
        "tax": tax_amount,
        
        "total_amount": total_amount,
        "balance_due": balance_due
    }

    # Validate the financial calculation.
    def to_number(value):
        if value is None:
            return None

        return float(value.replace(",", ""))

    try:

        sub = to_number(subtotal)
        disc = to_number(discount)
        ship = to_number(shipping)
        tax = to_number(tax_amount)
        total = to_number(total_amount)

        if (
            sub is not None
            and tax is not None
            and total is not None
        ):

            calculated_total = (
                sub - (disc or 0) + (ship or 0) + tax
            )

            if abs(calculated_total - total) < 0.02:

                extracted_data["calculation_check"] = "Passed"
                extracted_data["extraction_warnings"] = []

            else:

                extracted_data["calculation_check"] = (
                    "Review required"
                )

                extracted_data["extraction_warnings"] = [
                    f"Calculated total {calculated_total:,.2f} "
                    f"differs from extracted total {total:,.2f}."
                ]

        else:

            extracted_data["calculation_check"] = (
                "Insufficient financial data"
            )

            extracted_data["extraction_warnings"] = []

    except (ValueError, TypeError):

        extracted_data["calculation_check"] = "Review required"

        extracted_data["extraction_warnings"] = [
            "One or more financial values could not be parsed."
        ]

    return extracted_data





# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Document Intelligence System is running!",
        "status": "success"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

# PDF upload and text extraction endpoint
@app.post("/documents/extract-pdf")
async def extract_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    try:
        contents = await file.read()

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        # Extract text using native extraction and OCR
        extracted_pages = extract_text_from_scanned_pdf(contents)

        # Combine text from all pages
        full_text = "\n".join(
            page["text"] for page in extracted_pages
        )

        # Classify document
        document_type = classify_document(full_text)

        # Extract structured information
        extracted_information = extract_information(
        full_text,
        document_type
        )

        # Save document information to database
        new_document = Document(
             filename=file.filename,
              document_type=document_type,
             extracted_information=json.dumps(extracted_information),
             extracted_text=full_text
        )

        db.add(new_document)
        db.commit()
        db.refresh(new_document)
 
        return {
            "filename": file.filename,
            "document_type": document_type,
            "extracted_information": extracted_information,
            "total_pages": len(extracted_pages),
            "pages": extracted_pages
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"PDF processing failed: {str(e)}"
        )

    finally:
        await file.close()




def detect_excel_header(df, scan_rows=15):
    """
    Detect the most likely header row in an Excel worksheet.
    """

    best_row = None
    best_score = 0

    for index in range(min(scan_rows, len(df))):
        row = df.iloc[index].tolist()

        values = [
            value for value in row
            if pd.notna(value) and str(value).strip()
        ]

        if len(values) < 2:
            continue

        text_count = sum(
            isinstance(value, str)
            for value in values
        )

        text_ratio = text_count / len(values)

        unique_count = len(set(
            str(value).strip().lower()
            for value in values
        ))

        unique_ratio = unique_count / len(values)

        score = (
            text_ratio * 0.6
            + unique_ratio * 0.4
        )

        if text_ratio >= 0.5 and score > best_score:
            best_score = score
            best_row = index

    return best_row



# Excel upload and extraction endpoint
@app.post("/documents/extract-excel")
async def extract_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    filename = (file.filename or "").lower()

    if not filename.endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=400,
            detail="Only Excel files are supported."
        )

    try:
        contents = await file.read()

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="The uploaded Excel file is empty."
            )

        # Read all worksheets in one operation.
        workbook_data = pd.read_excel(
            io.BytesIO(contents),
            sheet_name=None,
            header=None
        )

        sheets = []

        for sheet_name, df in workbook_data.items():

            # Remove completely empty rows and columns.
            df = df.dropna(axis=0, how="all")
            df = df.dropna(axis=1, how="all")

            # Skip completely empty worksheets.
            if df.empty:
                continue

            # Detect the most likely header row.
            header_index = detect_excel_header(df)

            if header_index is not None:

                headers = df.iloc[header_index].tolist()

                columns = [
                    str(value).strip()
                    if pd.notna(value) and str(value).strip()
                    else f"Column {i + 1}"
                    for i, value in enumerate(headers)
                ]

                # Extract rows after the header.
                data_df = df.iloc[header_index + 1:].copy()

            else:
                # Use generic column names if no header is detected.
                columns = [
                    f"Column {i + 1}"
                    for i in range(df.shape[1])
                ]

                data_df = df.copy()

            # Remove any remaining completely empty data rows.
            data_df = data_df.dropna(axis=0, how="all")

            # Convert NaN values to None.
            data_df = data_df.astype(object).where(
                pd.notna(data_df), None
            )

            sheets.append({
                "sheet_name": sheet_name,
                "columns": columns,
                "row_count": len(data_df),
                "column_count": len(columns),
                "data": data_df.values.tolist()
            })

        # Prepare database records.
        extracted_json = json.dumps(
            {"sheets": sheets},
            default=str
        )

        extracted_text = json.dumps(
            sheets,
            default=str
        )

        new_document = Document(
            filename=file.filename,
            document_type="Excel Spreadsheet",
            extracted_information=extracted_json,
            extracted_text=extracted_text
        )

        db.add(new_document)
        db.commit()
        db.refresh(new_document)

        return {
            "filename": file.filename,
            "sheets": sheets
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=f"Excel processing failed: {str(e)}"
        )

    finally:
        await file.close()







# CSV upload and extraction endpoint
@app.post("/documents/extract-csv")
async def extract_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    filename = (file.filename or "").lower()

    if not filename.endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported."
        )

    try:
        contents = await file.read()

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="The uploaded CSV file is empty."
            )

        # Detect file encoding.
        try:
            decoded_text = contents.decode("utf-8-sig")
            encoding = "utf-8-sig"

        except UnicodeDecodeError:
            try:
                decoded_text = contents.decode("cp1252")
                encoding = "cp1252"

            except UnicodeDecodeError:
                raise HTTPException(
                    status_code=400,
                    detail="Unsupported CSV encoding."
                )

        # Detect the CSV delimiter from a sample.
        sample = decoded_text[:65536]

        try:
            dialect = csv.Sniffer().sniff(
                sample,
                delimiters=",;\t|"
            )
            delimiter = dialect.delimiter

        except csv.Error:
            delimiter = ","

        # Use pandas' C parser for faster processing.
        dataframe = pd.read_csv(
            BytesIO(contents),
            sep=delimiter,
            encoding=encoding,
            low_memory=False
        )

        # Remove completely empty rows and columns.
        dataframe = dataframe.dropna(
            axis=0,
            how="all"
        )

        dataframe = dataframe.dropna(
            axis=1,
            how="all"
        )

        # Convert missing values to None.
        dataframe = dataframe.astype(object).where(
            pd.notna(dataframe), None
        )

        # Extract the first 20 rows for preview.
        preview = dataframe.head(20).to_dict(
            orient="records"
        )

        # Prepare response data.
        extracted_information = {
            "total_rows": len(dataframe),
            "total_columns": len(dataframe.columns),
            "columns": [
                str(column)
                for column in dataframe.columns
            ],
            "preview_rows": len(preview),
            "delimiter": (
                "Tab" if delimiter == "\t" else delimiter
            ),
            "data": preview
        }

        # Save document to database.
        new_document = Document(
            filename=file.filename,
            document_type="CSV Spreadsheet",
            extracted_information=json.dumps(
                extracted_information,
                default=str
            ),
            extracted_text=decoded_text
        )

        db.add(new_document)
        db.commit()
        db.refresh(new_document)

        return {
            "filename": file.filename,
            **extracted_information
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=f"CSV processing failed: {str(e)}"
        )

    finally:
        await file.close()





if __name__ == "__main__":
    print("OCR functions loaded successfully!")




@app.get("/documents/history")
def get_document_history(
    search: str = None,
    document_type: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(Document)

    if search:
        query = query.filter(
            (Document.filename.ilike(f"%{search}%")) |
            (Document.document_type.ilike(f"%{search}%"))
        )

    if document_type:
        query = query.filter(
            Document.document_type == document_type
        )

    documents = (
        query
        .order_by(Document.upload_date.desc())
        .all()
    )

    history = []

    for document in documents:
        history.append({
            "id": document.id,
            "filename": document.filename,
            "document_type": document.document_type,
            "extracted_information": json.loads(
                document.extracted_information
            ) if document.extracted_information else {},
            "upload_date": document.upload_date.isoformat()
            if document.upload_date else None
        })

    return {
        "total_documents": len(history),
        "documents": history
    }

# Delete a document from the database
@app.delete("/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    db.delete(document)
    db.commit()

    return {
        "message": "Document deleted successfully"
    }