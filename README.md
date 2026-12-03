# AI Document Intelligence System

## 1. Project Overview

The AI Document Intelligence System is a web-based application designed to upload, extract, classify, and manage business documents. It supports PDF, Excel, and CSV files and provides a dashboard for viewing document history and extracted information.

## 2. Key Features

- **PDF Extraction:** Extracts text from PDF documents and supports OCR for scanned content.
- **Excel Extraction:** Reads Excel workbooks and extracts data from multiple sheets.
- **CSV Extraction:** Extracts structured tabular data and displays a preview.
- **Document Classification:** Classifies documents using keyword-based rules.
- **Information Extraction:** Identifies selected invoice details, including invoice number, dates, subtotal, tax, and total amount.
- **Document History:** Stores uploaded documents and their extracted information.
- **Search and Filtering:** Finds documents by filename and document type.
- **Dashboard Statistics:** Displays total documents and category-based counts.
- **Document Management:** Allows users to view details and delete saved documents.

## 3. Technologies Used

### Frontend
- React.js
- Vite
- HTML
- CSS
- JavaScript

### Backend
- Python
- FastAPI
- SQLAlchemy
- Pandas
- PyMuPDF
- Pytesseract

### Database
- SQLite

## 4. Project Structure

```text
document-intelligence/
│
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── documents.db
│   └── venv/
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
└── README.md
```

## 5. Installation and Setup

### Backend Setup

Open a terminal and navigate to the backend directory:

```powershell
cd backend
```

Install the required Python packages if a requirements file is available:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start the FastAPI server:

```powershell
.\venv\Scripts\python.exe -m uvicorn main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### Frontend Setup

Open another terminal:

```powershell
cd frontend
```

Install dependencies:

```powershell
npm.cmd install
```

Start the frontend:

```powershell
npm.cmd run dev
```

Frontend URL:

`http://localhost:5173`

## 6. How to Use the Application

1. Open the frontend application in a browser.
2. Select a PDF, Excel, or CSV file.
3. Click **Upload & Extract**.
4. Review the extracted information.
5. View uploaded documents in the Document History section.
6. Search or filter documents.
7. Click **View Details** to inspect saved information.
8. Click **Delete** to remove a document from the database.

## 7. Database Management

The application uses SQLite to store document records, including filenames, document types, extracted information, extracted text, and upload dates.

SQLAlchemy is used to interact with the database.

## 8. Current Limitations

- Document classification currently uses keyword-based rules rather than a trained machine learning model.
- Information extraction is limited to the fields supported by the implemented extraction rules.
- OCR accuracy depends on document quality and the installed language data.
- The application currently uses a local SQLite database.

## 9. Future Improvements

- Machine learning-based document classification.
- More advanced information extraction.
- Support for additional document formats.
- User authentication and role-based access.
- Cloud database integration.
- Improved OCR and multilingual document support.

## 10. Conclusion

The AI Document Intelligence System provides a foundation for automated document processing and management. By combining document extraction, classification, database storage, and a web-based dashboard, the application helps organize and retrieve information from different business document formats.