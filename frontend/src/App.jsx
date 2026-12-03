import { useEffect, useState } from 'react'
import './App.css'

function App() {
  const [file, setFile] = useState(null)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [history, setHistory] = useState([])
  const [allHistory, setAllHistory] = useState([])
  const [selectedDocument, setSelectedDocument] = useState(null)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [historySearch, setHistorySearch] = useState('')
  const [historyType, setHistoryType] = useState('')

  const totalDocuments = allHistory.length

  const invoiceCount = allHistory.filter(
    (doc) => doc.document_type === 'Invoice'
  ).length

  const resumeCount = allHistory.filter(
    (doc) => doc.document_type === 'Resume'
  ).length

  const academicCount = allHistory.filter(
    (doc) => doc.document_type === 'Academic Document'
  ).length

  // ==========================================
  // FETCH DOCUMENT HISTORY
  // ==========================================

  const fetchHistory = async (
    searchTerm = '',
    selectedType = ''
  ) => {
    setHistoryLoading(true)

    try {
      const params = new URLSearchParams()

      if (searchTerm) {
        params.append('search', searchTerm)
      }

      if (selectedType) {
        params.append('document_type', selectedType)
      }

      const response = await fetch(
        `/api/documents/history?${params.toString()}`
      )

      if (!response.ok) {
        throw new Error('Failed to load document history')
      }

      const data = await response.json()

      setHistory(data.documents || [])

      if (!searchTerm && !selectedType) {
        setAllHistory(data.documents || [])
      }
    } catch (err) {
      console.error('History error:', err)
    } finally {
      setHistoryLoading(false)
    }
  }

  // ==========================================
  // DELETE DOCUMENT
  // ==========================================

  const handleDelete = async (documentId) => {
    const confirmed = window.confirm(
      'Are you sure you want to delete this document?'
    )

    if (!confirmed) return

    try {
      const response = await fetch(
        `/api/documents/${documentId}`,
        {
          method: 'DELETE',
        }
      )

      if (!response.ok) {
        throw new Error('Failed to delete document')
      }

      if (selectedDocument?.id === documentId) {
        setSelectedDocument(null)
      }

      await fetchHistory()

      alert('Document deleted successfully!')
    } catch (error) {
      console.error('Delete error:', error)
      alert('Unable to delete document.')
    }
  }

  // ==========================================
  // LOAD HISTORY WHEN COMPONENT MOUNTS
  // ==========================================

  useEffect(() => {
    fetchHistory()
  }, [])

  // ==========================================
  // FILE UPLOAD HANDLER
  // ==========================================

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a document first.')
      return
    }

    const extension = file.name.split('.').pop().toLowerCase()

    const endpoints = {
      pdf: '/api/documents/extract-pdf',
      xlsx: '/api/documents/extract-excel',
      xls: '/api/documents/extract-excel',
      csv: '/api/documents/extract-csv',
    }

    const endpoint = endpoints[extension]

    if (!endpoint) {
      setError('Unsupported file format.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Upload failed')
      }

      setResult(data)

      // Refresh document history after successful upload
      await fetchHistory()
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  // ==========================================
  // MAIN APPLICATION UI
  // ==========================================

  return (
    <div className="app">
      {/* HEADER SECTION */}

      <header>
        <h1>AI Document Intelligence</h1>

        <p>
          Upload, extract and analyze your business documents.
        </p>
      </header>

      <main>
        {/* ========================================== */}
        {/* UPLOAD SECTION */}
        {/* ========================================== */}

        <section className="upload-card">
          <h2>Upload Your Document</h2>

          <p>Supported formats: PDF, Excel and CSV</p>

          <input
            type="file"
            accept=".pdf,.xlsx,.xls,.csv"
            onChange={(e) => {
              setFile(e.target.files[0])
              setResult(null)
              setError('')
            }}
          />

          {file && (
            <p>Selected: {file.name}</p>
          )}

          <button
            onClick={handleUpload}
            disabled={loading}
          >
            {loading ? 'Processing...' : 'Upload & Extract'}
          </button>

          {error && (
            <p className="error">{error}</p>
          )}
        </section>

        {/* ========================================== */}
        {/* RESULTS SECTION */}
        {/* ========================================== */}

        {result && (
          <section className="result-card">
            <h2>Extraction Results</h2>

            <p>
              <strong>Filename:</strong> {result.filename}
            </p>

            {/* ========================================== */}
            {/* DOCUMENT CLASSIFICATION */}
            {/* ========================================== */}

            {result.document_type && (
              <div className="document-summary">
                <h3>
                  Document Type: {result.document_type}
                </h3>
              </div>
            )}

            {/* ========================================== */}
            {/* STRUCTURED INFORMATION */}
            {/* ========================================== */}

            {result.extracted_information && (
              <div className="invoice-details">
                <h3>Extracted Invoice Information</h3>

                {/* GENERAL INFORMATION */}

                <div className="invoice-grid">
                  {Object.entries(result.extracted_information)
                    .filter(
                      ([field]) =>
                        ![
                          'subtotal',
                          'tax',
                          'total_amount',
                        ].includes(field)
                    )
                    .map(([field, value]) => (
                      <div
                        className="info-box"
                        key={field}
                      >
                        <span>
                          {field.replaceAll('_', ' ')}
                        </span>

                        <strong>
                          {value ?? 'Not found'}
                        </strong>
                      </div>
                    ))}
                </div>

                {/* ========================================== */}
                {/* FINANCIAL SUMMARY */}
                {/* ========================================== */}

                <div className="financial-summary">
                  <h3>Financial Summary</h3>

                  <div className="financial-grid">
                    {[
                      'subtotal',
                      'tax',
                      'total_amount',
                    ].map((field) => (
                      <div
                        className={`financial-box ${
                          field === 'total_amount'
                            ? 'total-box'
                            : ''
                        }`}
                        key={field}
                      >
                        <span>
                          {field.replaceAll('_', ' ')}
                        </span>

                        <strong>
                          {result.extracted_information[field] ?? 'Not found'}
                        </strong>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* ========================================== */}
            {/* PDF EXTRACTED TEXT */}
            {/* ========================================== */}

            {result.pages && (
              <div className="extracted-content">
                <h3>Extracted PDF Content</h3>

                {result.pages.map((page) => (
                  <div key={page.page}>
                    <h4>Page {page.page}</h4>
                    <p>{page.text}</p>
                  </div>
                ))}
              </div>
            )}

            {/* ========================================== */}
            {/* EXCEL SHEET RESULTS */}
            {/* ========================================== */}

            {result.sheets && (
              <div className="extracted-content">
                <h3>Excel Data</h3>

                {Object.entries(result.sheets).map(
                  ([sheet, rows]) => {
                    const columns =
                      rows.length > 0
                        ? Object.keys(rows[0])
                        : []

                    return (
                      <div key={sheet}>
                        <h4>{sheet}</h4>

                        <div className="table-container">
                          <table>
                            <thead>
                              <tr>
                                {columns.map((column) => (
                                  <th key={column}>
                                    {column}
                                  </th>
                                ))}
                              </tr>
                            </thead>

                            <tbody>
                              {rows.map((row, index) => (
                                <tr key={index}>
                                  {columns.map((column) => (
                                    <td key={column}>
                                      {row[column] ?? '-'}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )
                  }
                )}
              </div>
            )}

            {/* ========================================== */}
            {/* CSV RESULTS */}
            {/* ========================================== */}

            {result.data && (
              <div className="extracted-content">
                <h3>CSV Data Preview</h3>

                <p>
                  Total Rows: {result.total_rows} |
                  Total Columns: {result.total_columns}
                </p>

                <div className="table-container">
                  <table>
                    <thead>
                      <tr>
                        {result.columns.map((column) => (
                          <th key={column}>
                            {column}
                          </th>
                        ))}
                      </tr>
                    </thead>

                    <tbody>
                      {result.data.map((row, index) => (
                        <tr key={index}>
                          {result.columns.map((column) => (
                            <td key={column}>
                              {row[column] ?? '-'}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </section>
        )}

        {/* ========================================== */}
        {/* DOCUMENT HISTORY */}
        {/* ========================================== */}

        <section className="history-card">
          <h2>Document History</h2>

          <div className="stats-grid">
            <div className="stat-card">
              <h3>Total Documents</h3>
              <p>{totalDocuments}</p>
            </div>

            <div className="stat-card">
              <h3>Invoices</h3>
              <p>{invoiceCount}</p>
            </div>

            <div className="stat-card">
              <h3>Resumes</h3>
              <p>{resumeCount}</p>
            </div>

            <div className="stat-card">
              <h3>Academic Documents</h3>
              <p>{academicCount}</p>
            </div>
          </div>

          <div className="history-filters">
            <input
              id="history-search"
              type="text"
              placeholder="Search by filename..."
              value={historySearch}
              onChange={(e) => {
                const value = e.target.value
                setHistorySearch(value)
                fetchHistory(value, historyType)
              }}
            />

            <select
              value={historyType}
              onChange={(e) => {
                const value = e.target.value
                setHistoryType(value)
                fetchHistory(historySearch, value)
              }}
            >
              <option value="">All Document Types</option>
              <option value="Invoice">Invoice</option>
              <option value="Resume">Resume</option>
              <option value="Academic Document">Academic Document</option>
              <option value="Legal Document">Legal Document</option>
              <option value="Business Report">Business Report</option>
              <option value="Receipt">Receipt</option>
              <option value="Bank Statement">Bank Statement</option>
              <option value="Purchase Order">Purchase Order</option>
              <option value="Business Letter">Business Letter</option>
              <option value="Excel Spreadsheet">Excel Spreadsheet</option>
              <option value="CSV Spreadsheet">CSV Spreadsheet</option>
              <option value="Unknown">Unknown</option>
            </select>
          </div>

          {historyLoading ? (
            <p>Loading document history...</p>
          ) : history.length === 0 ? (
            <p>No documents uploaded yet.</p>
          ) : (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Filename</th>
                    <th>Document Type</th>
                    <th>Upload Date</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {history.map((document) => (
                    <tr key={document.id}>
                      <td>{document.id}</td>
                      <td>{document.filename}</td>
                      <td>{document.document_type}</td>
                      <td>{document.upload_date}</td>

                      <td>
                        <div className="action-buttons">
                          <button
                            onClick={() => setSelectedDocument(document)}
                          >
                            View Details
                          </button>

                          <button
                            onClick={() => handleDelete(document.id)}
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* ========================================== */}
          {/* SELECTED DOCUMENT DETAILS */}
          {/* ========================================== */}

          {selectedDocument && (
            <div className="extracted-content">
              <h3>Document Details</h3>

              <p>
                <strong>Filename:</strong>{' '}
                {selectedDocument.filename}
              </p>

              <p>
                <strong>Document Type:</strong>{' '}
                {selectedDocument.document_type}
              </p>

              <h4>Extracted Information</h4>

              {selectedDocument.extracted_information &&
                Object.entries(
                  selectedDocument.extracted_information
                ).map(([field, value]) => (
                  <p key={field}>
                    <strong>
                      {field.replaceAll('_', ' ')}:
                    </strong>{' '}
                    {typeof value === 'object' && value !== null
                      ? JSON.stringify(value, null, 2)
                      : String(value ?? '')}
                  </p>
                ))}

              <button onClick={() => setSelectedDocument(null)}>
                Close Details
              </button>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}

export default App