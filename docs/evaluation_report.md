# Evaluation Report

## AI-Powered Document Intelligence System

**Project:** AI-Powered Document Intelligence System
**Evaluation Type:** Functional Testing and Processing Performance
**Testing Environment:** Local React + FastAPI application
**Database:** SQLite

---

## 1. Introduction

The purpose of this evaluation is to assess the document-processing capabilities of the AI-Powered Document Intelligence System.

The system was evaluated using different document formats and processing scenarios, including digital PDFs, scanned PDFs, image OCR, Excel workbooks, and CSV files.

The evaluation focused on:

- Document processing success rate.
- Document extraction quality.
- Processing time.
- Multi-page PDF handling.
- Multi-sheet Excel handling.
- Large CSV processing.
- OCR performance under challenging image conditions.
- Error handling for invalid or corrupted documents.

## 2. Testing Methodology

Sample documents were uploaded through the React frontend. The processing results were inspected and compared with the original documents.

Processing status, extraction quality, and processing time were recorded for each test.

Extraction quality was classified as:

- **Correct:** Extracted information matched the original document.
- **Partially correct:** Some information was missing or incorrectly extracted.
- **Incorrect:** The extracted information was substantially inaccurate or unavailable.

The recorded processing times are based on the reported results from the test sessions.

## 3. Test Results

| Test | Test Scenario                | Filename                            | Status  | Time (s) | Quality   |
| ---- | ---------------------------- | ----------------------------------- | ------- | -------: | --------- |
| 01   | Digital PDF                  | INV-2026-002 (1).pdf                | Success |      1.9 | Correct   |
| 02   | Scanned PDF OCR              | INV-2026-002.pdf                    | Success |      2.4 | Correct   |
| 03   | JPG Image OCR                | invoice_image_01.jpg                | Failed  |      0.0 | Incorrect |
| 04   | Excel Extraction             | invoices.xlsx                       | Success |      1.4 | Correct   |
| 05   | CSV Extraction               | invoices.csv                        | Success |      1.5 | Correct   |
| 06   | Multi-page PDF               | multipage__04.pdf                   | Success |      2.8 | Correct   |
| 07   | Multi-sheet Excel            | multiInvoices.xlsx                  | Success |      1.7 | Correct   |
| 08   | Large CSV (1,900 rows)       | invoicesS.csv                       | Success |      4.8 | Correct   |
| 09   | Poor-quality Scanned PDF OCR | Assignment (Group-3 section-K ).pdf | Success |      6.4 | Correct   |

## 4. Performance Evaluation

Based on the nine tests with reported outcomes:

### 4.1 Processing Success Rate

Successful processing: 8
Failed processing: 1
Total tests with known outcomes: 9

Processing success rate:

**(8 / 9) × 100 = 88.89%**

### 4.2 Average Processing Time

The average is calculated using successful tests only.

Total successful processing time:

1.9 + 2.4 + 1.4 + 1.5 + 2.8 + 1.7 + 4.8 + 6.4 = 22.9 seconds

Number of successful tests: 8

**Average processing time = 22.9 / 8 = 2.86 seconds**

### 4.3 Extraction Quality

All eight successfully processed documents were reported as having correct extraction quality.

Observed result: 8 out of 8 successful tests were marked Correct.

This represents the observed outcome of the tested samples, not a statistically established extraction-accuracy rate.

### 4.4 Performance Summary

| Evaluation Metric                  |       Result |
| ---------------------------------- | -----------: |
| Tests with known outcomes          |            9 |
| Successful tests                   |            8 |
| Failed tests                       |            1 |
| Processing success rate            |       88.89% |
| Average successful processing time | 2.86 seconds |
| Successful tests marked Correct    |          8/8 |
| Largest reported CSV               |   1,900 rows |

## 5. Detailed Findings

### 5.1 Digital PDF Extraction

The digital PDF sample was processed successfully in 1.9 seconds. The extracted information was reported as correct.

### 5.2 Scanned PDF OCR

The scanned PDF was processed successfully in 2.4 seconds. OCR extracted the information correctly in the tested sample.

### 5.3 Image OCR

The JPG image test failed because direct image OCR was reported as not implemented.

This identifies a limitation in the current implementation and an area for future development.

### 5.4 Excel Extraction

The Excel sample was processed successfully in 1.4 seconds. The extracted information was reported as correct.

### 5.5 CSV Extraction

The standard CSV sample was processed successfully in 1.5 seconds with correct extraction.

### 5.6 Multi-page PDF Processing

The multi-page PDF sample was processed successfully in 2.8 seconds. The extracted information was reported as correct.

### 5.7 Multi-sheet Excel Processing

The multi-sheet Excel sample was processed successfully in 1.7 seconds. The extracted information was reported as correct.

### 5.8 Large CSV Processing

The system successfully processed a CSV file containing approximately 1,900 rows in 4.8 seconds.

The extracted information was reported as correct.

### 5.9 Poor-quality Scanned PDF OCR

A blurry, low-resolution scanned PDF was processed successfully in 6.4 seconds.

The extracted information was reported as correct, indicating promising OCR performance on this particular challenging sample.

### 5.10 Corrupted PDF Handling

The corrupted PDF test outcome has not yet been included because its result was not provided.

This test should be completed and documented before making conclusions about corrupted-file handling.

## 6. Identified Limitations

Based on the completed tests, the following limitations and evaluation gaps were identified:

1. **Direct Image OCR:** JPG image OCR was not implemented and failed during testing.
2. **Limited Test Sample:** The evaluation used a relatively small number of documents.
3. **Extraction Accuracy Measurement:** Extraction quality was assessed through manual comparison. A larger ground-truth dataset is required for formal field-level accuracy measurement.
4. **OCR Evaluation:** More scanned documents with different resolutions, orientations, and quality levels should be tested.
5. **Error Handling:** Corrupted-file handling still requires a recorded test result.

## 7. Recommendations for Future Improvement

- Implement direct JPG and PNG image OCR.
- Expand testing with more diverse PDF, Excel, and CSV samples.
- Introduce automated validation of extracted invoice fields.
- Evaluate OCR using Character Error Rate (CER) and Word Error Rate (WER).
- Improve error handling for corrupted and unsupported documents.
- Conduct performance testing with larger datasets.
- Maintain a labeled ground-truth dataset for objective extraction evaluation.

## 8. Conclusion

The evaluation demonstrated that the AI-Powered Document Intelligence System successfully processed the tested digital PDFs, scanned PDFs, Excel workbooks, and CSV files.

The system also successfully handled the tested multi-page PDF, multi-sheet Excel workbook, and a CSV containing approximately 1,900 rows.

Among the nine tests with reported outcomes, eight were successful, resulting in an observed processing success rate of 88.89%. The average processing time across successful tests was approximately 2.86 seconds.

The primary identified implementation limitation was the absence of direct JPG image OCR support. Further evaluation is also required to establish robust extraction accuracy and corrupted-file handling.

Overall, the results demonstrate promising functionality for the tested document-processing scenarios, while highlighting areas that require further development and testing.

---

**Evaluation status:** Preliminary report based on nine tests with reported outcomes. Test 10 and any additional validation measurements should be added before submitting the final evaluation.
