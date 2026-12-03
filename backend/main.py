
from fastapi import FastAPI, UploadFile, File, HTTPException
import pymupdf as fitz
import io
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

    extracted_data = {}

    if document_type == "Invoice":

        date_pattern = (
            r"(?:"
            r"\d{1,2}[\/\-.]\d{1,2}[\/\-.]\d{2,4}"
            r"|"
            r"[A-Za-z]+\s+\d{1,2},?\s+\d{4}"
            r"|"
            r"\d{1,2}\s+[A-Za-z]+\s+\d{4}"
            r")"
        )

        patterns = {

            "invoice_number": (
                r"(?:invoice\s*(?:no|number|#))"
                r"\s*[:#\-]?\s*([A-Z0-9\-\/]+)"
            ),

            "invoice_date": (
                r"(?:invoice\s*date|date)"
                r"\s*[:\-]?\s*(" + date_pattern + r")"
            ),

            "due_date": (
                r"(?:due\s*date|payment\s*due)"
                r"\s*[:\-]?\s*(" + date_pattern + r")"
            ),

            "total_amount": (
                r"(?:total\s*(?:amount|payable|due)|"
                r"amount\s*due|grand\s*total)"
                r"\s*[:\-]?\s*(?:BDT|Tk\.?|৳|\$)?\s*"
                r"([\d,]+\.?\d*)"
            ),

            "order_number": (
                r"order\s*(?:no|number|#)"
                r"\s*[:#\-]?\s*([A-Z0-9\-\/]+)"
            ),

            "subtotal": (
                r"sub\s*total"
                r"\s*[:\-]?\s*(?:BDT|Tk\.?|৳|\$)?\s*"
                r"([\d,]+\.?\d*)"
            ),

            "tax": (
                r"tax"
                r"\s*[:\-]?\s*(?:BDT|Tk\.?|৳|\$)?\s*"
                r"([\d,]+\.?\d*)"
            )

        }

        # Extract information using regular expressions
        for field, pattern in patterns.items():

            matches = re.findall(
                pattern,
                text,
                re.IGNORECASE
            )

            if field == "subtotal" and matches:

                extracted_data[field] = matches[-1].strip()

            else:

                extracted_data[field] = (
                    matches[0].strip()
                    if matches else None
                )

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




# Excel upload and extraction endpoint
@app.post("/documents/extract-excel")
async def extract_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    filename = file.filename.lower()

    if not filename.endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=400,
            detail="Only Excel files are supported."
        )

    try:
        contents = await file.read()

        excel_file = pd.ExcelFile(io.BytesIO(contents))

        sheets = []

        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(
                excel_file,
                sheet_name=sheet_name,
                header=None
            )

            # Remove completely empty rows and columns
            df = df.dropna(axis=0, how="all")
            df = df.dropna(axis=1, how="all")

            # Convert empty cells to None
            df = df.astype(object).where(pd.notna(df), None)

            sheets.append({
                "sheet_name": sheet_name,
                "columns": [
                    f"Column {i + 1}" for i in range(df.shape[1])
                ],
                "data": df.values.tolist()
            })

        # Save extracted document to database
        new_document = Document(
            filename=file.filename,
            document_type="Excel Spreadsheet",
            extracted_information=json.dumps(
                {"sheets": sheets},
                default=str
            ),
            extracted_text=json.dumps(sheets, default=str)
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
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported."
        )

    try:
        contents = await file.read()

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        # Read CSV data
        dataframe = pd.read_csv(BytesIO(contents))

        # Clean missing values
        dataframe = dataframe.astype(object).where(
            pd.notna(dataframe), None
        )

        # Extract only the first 20 rows for preview
        preview = dataframe.head(20).to_dict(
            orient="records"
        )

        # Prepare response data
        extracted_information = {
            "total_rows": len(dataframe),
            "total_columns": len(dataframe.columns),
            "columns": list(dataframe.columns),
            "preview_rows": len(preview),
            "data": preview
        }

        # Save document to database
        new_document = Document(
            filename=file.filename,
            document_type="CSV Spreadsheet",
            extracted_information=json.dumps(
                extracted_information,
                default=str
            ),
            extracted_text=contents.decode(
                "utf-8-sig",
                errors="replace"
            )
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