import { useState, useEffect, useCallback } from 'react';
import {
  Upload,
  FileText,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  RefreshCw,
  Search,
  Edit3,
  Save,
  Clock,
  Eye,
  Code2,
} from 'lucide-react';
import './App.css';

const API_BASE = 'http://127.0.0.1:8000';

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState(null);
  const [viewTab, setViewTab] = useState('details'); // 'details' | 'json' | 'raw'

  // Manual correction form state
  const [isEditing, setIsEditing] = useState(false);
  const [editForm, setEditForm] = useState({
    invoice_number: '',
    invoice_date: '',
    supplier_name: '',
    customer_name: '',
    subtotal: '',
    tax: '',
    total: '',
    currency: 'BDT',
  });

  // Fetch all documents from the backend API
  const fetchDocuments = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/documents`);
      if (!res.ok) throw new Error('Failed to fetch documents');
      const data = await res.json();
      setDocuments(Array.isArray(data) ? data : []);
      if (selectedDoc) {
        const updated = data.find((d) => d.id === selectedDoc.id);
        if (updated) setSelectedDoc(updated);
      }
    } catch (err) {
      setMessage({ type: 'error', text: `Backend connection error: ${err.message}` });
    } finally {
      setLoading(false);
    }
  }, [selectedDoc?.id]);

  // Initial load and auto-refresh polling every 4 seconds
  useEffect(() => {
    fetchDocuments();
    const interval = setInterval(() => {
      fetchDocuments();
    }, 4000);
    return () => clearInterval(interval);
  }, [fetchDocuments]);

  // Handle multiple file uploads
  const handleFileUpload = async (e) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;

    setUploading(true);
    setMessage(null);
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
      formData.append('files', files[i]);
    }

    try {
      const res = await fetch(`${API_BASE}/api/documents/upload`, {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Upload failed');
      setMessage({
        type: 'success',
        text: `${files.length} file(s) uploaded successfully! Processing started...`,
      });
      fetchDocuments();
    } catch (err) {
      setMessage({ type: 'error', text: err.message });
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  // Populate edit form when a document is selected
  const handleSelectDoc = (doc) => {
    setSelectedDoc(doc);
    setIsEditing(false);
    setViewTab('details');
    const extracted = doc.extracted_json || {};
    setEditForm({
      invoice_number: doc.invoice_number || extracted.invoice_number || '',
      invoice_date: extracted.invoice_date || '',
      supplier_name: extracted.supplier_name || '',
      customer_name: extracted.customer_name || '',
      subtotal: doc.subtotal ?? extracted.subtotal ?? '',
      tax: doc.tax ?? extracted.tax ?? '',
      total: doc.total ?? extracted.total ?? '',
      currency: doc.currency || extracted.currency || 'BDT',
    });
  };

  // Save manual corrections via PUT /api/documents/{id}/correct
  const handleSaveCorrection = async () => {
    if (!selectedDoc) return;
    try {
      const payload = {
        invoice_number: editForm.invoice_number || null,
        invoice_date: editForm.invoice_date || null,
        supplier_name: editForm.supplier_name || null,
        customer_name: editForm.customer_name || null,
        subtotal: editForm.subtotal === '' ? null : Number(editForm.subtotal),
        tax: editForm.tax === '' ? null : Number(editForm.tax),
        total: editForm.total === '' ? null : Number(editForm.total),
        currency: editForm.currency || 'BDT',
      };
      const res = await fetch(`${API_BASE}/api/documents/${selectedDoc.id}/correct`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Failed to save correction');
      setSelectedDoc(data.document || selectedDoc);
      setIsEditing(false);
      setMessage({ type: 'success', text: 'Correction saved and re-validated successfully.' });
      fetchDocuments();
    } catch (err) {
      setMessage({ type: 'error', text: err.message });
    }
  };

  // Reprocess a failed or existing document via POST /api/documents/{id}/reprocess
  const handleReprocess = async (docId) => {
    try {
      const res = await fetch(`${API_BASE}/api/documents/${docId}/reprocess`, {
        method: 'POST',
      });
      if (!res.ok) throw new Error('Failed to trigger reprocessing');
      setMessage({ type: 'success', text: `Document #${docId} queued for reprocessing.` });
      fetchDocuments();
    } catch (err) {
      setMessage({ type: 'error', text: err.message });
    }
  };

  // Filter documents by search query and processing status
  const filteredDocs = documents.filter((doc) => {
    const q = searchQuery.toLowerCase();
    const extracted = doc.extracted_json || {};
    const matchesSearch =
      !q ||
      (doc.filename || '').toLowerCase().includes(q) ||
      (doc.invoice_number || '').toLowerCase().includes(q) ||
      (extracted.supplier_name || '').toLowerCase().includes(q) ||
      (extracted.customer_name || '').toLowerCase().includes(q) ||
      (doc.raw_text || '').toLowerCase().includes(q);

    const matchesStatus = statusFilter === 'all' || doc.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  // Compute summary metrics for the dashboard cards
  const stats = {
    total: documents.length,
    completed: documents.filter((d) => d.status === 'completed').length,
    review: documents.filter((d) => d.needs_manual_review).length,
    failed: documents.filter((d) => d.status === 'failed').length,
  };

  return (
    <div className="app-container">
      {/* Header */}
      <header className="header">
        <div>
          <h1>AI-Powered Document Intelligence</h1>
          <p className="subtitle">Automated OCR, Extraction, Validation & Review Dashboard</p>
        </div>
        <button className="btn btn-secondary" onClick={fetchDocuments} disabled={loading}>
          <RefreshCw size={16} className={loading ? 'spin' : ''} />
          Refresh
        </button>
      </header>

      {/* Notification Banner */}
      {message && (
        <div className={`alert alert-${message.type}`}>
          <span>{message.text}</span>
          <button className="alert-close" onClick={() => setMessage(null)}>×</button>
        </div>
      )}

      {/* Summary Stats Cards */}
      <section className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Total Documents</span>
          <span className="stat-value">{stats.total}</span>
        </div>
        <div className="stat-card success">
          <span className="stat-label">Completed</span>
          <span className="stat-value">{stats.completed}</span>
        </div>
        <div className="stat-card warning">
          <span className="stat-label">Needs Review</span>
          <span className="stat-value">{stats.review}</span>
        </div>
        <div className="stat-card danger">
          <span className="stat-label">Failed</span>
          <span className="stat-value">{stats.failed}</span>
        </div>
      </section>

      {/* Upload Section */}
      <section className="upload-card">
        <label className="upload-area">
          <Upload size={32} className="upload-icon" />
          <div>
            <strong>Click to upload multiple documents</strong>
            <p>Supported: PDF, JPG, PNG, TIFF, XLSX, XLS, CSV</p>
          </div>
          <input
            type="file"
            multiple
            accept=".pdf,.jpg,.jpeg,.png,.tiff,.xlsx,.xls,.csv"
            onChange={handleFileUpload}
            disabled={uploading}
            hidden
          />
        </label>
        {uploading && <p className="uploading-text">Uploading files, please wait...</p>}
      </section>

      {/* Main Content Split View */}
      <div className="main-grid">
        {/* Left Panel: Document List & Search */}
        <section className="panel">
          <div className="panel-header">
            <h2>Documents ({filteredDocs.length})</h2>
            <div className="controls">
              <div className="search-box">
                <Search size={16} />
                <input
                  type="text"
                  placeholder="Search invoice, filename, supplier..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="status-select"
              >
                <option value="all">All Status</option>
                <option value="completed">Completed</option>
                <option value="pending">Pending</option>
                <option value="processing">Processing</option>
                <option value="failed">Failed</option>
              </select>
            </div>
          </div>

          <div className="doc-list">
            {filteredDocs.length === 0 ? (
              <div className="empty-state">No documents found.</div>
            ) : (
              filteredDocs.map((doc) => (
                <div
                  key={doc.id}
                  className={`doc-item ${selectedDoc?.id === doc.id ? 'active' : ''}`}
                  onClick={() => handleSelectDoc(doc)}
                >
                  <div className="doc-item-top">
                    <div className="doc-title">
                      <FileText size={16} />
                      <span>#{doc.id} — {doc.filename || 'Untitled'}</span>
                    </div>
                    <StatusBadge status={doc.status} />
                  </div>
                  <div className="doc-item-meta">
                    <span>Inv: {doc.invoice_number || 'N/A'}</span>
                    <span>
                      Total: {doc.total != null ? `${doc.currency || 'BDT'} ${doc.total}` : 'N/A'}
                    </span>
                    {doc.needs_manual_review && (
                      <span className="badge-review">
                        <AlertTriangle size={12} /> Needs Review
                      </span>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </section>

        {/* Right Panel: Inspector, Details & Edit Form */}
        <section className="panel">
          {!selectedDoc ? (
            <div className="empty-state center">
              Select a document from the left panel to inspect extracted data, validation errors, and JSON.
            </div>
          ) : (
            <div className="inspector">
              <div className="inspector-header">
                <div>
                  <h2>Document #{selectedDoc.id}</h2>
                  <p className="subtitle">{selectedDoc.filename}</p>
                </div>
                <div className="inspector-actions">
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => handleReprocess(selectedDoc.id)}
                  >
                    <RefreshCw size={14} /> Reprocess
                  </button>
                  {!isEditing ? (
                    <button
                      className="btn btn-primary btn-sm"
                      onClick={() => setIsEditing(true)}
                    >
                      <Edit3 size={14} /> Edit / Correct
                    </button>
                  ) : (
                    <button
                      className="btn btn-success btn-sm"
                      onClick={handleSaveCorrection}
                    >
                      <Save size={14} /> Save Correction
                    </button>
                  )}
                </div>
              </div>

              {/* View Tabs */}
              <div className="tabs">
                <button
                  className={viewTab === 'details' ? 'tab active' : 'tab'}
                  onClick={() => setViewTab('details')}
                >
                  <Eye size={14} /> Details & Review
                </button>
                <button
                  className={viewTab === 'json' ? 'tab active' : 'tab'}
                  onClick={() => setViewTab('json')}
                >
                  <Code2 size={14} /> Extracted JSON
                </button>
                <button
                  className={viewTab === 'raw' ? 'tab active' : 'tab'}
                  onClick={() => setViewTab('raw')}
                >
                  <FileText size={14} /> Raw OCR Text
                </button>
              </div>

              {/* Processing Error Alert */}
              {selectedDoc.error_message && (
                <div className="alert alert-error small">
                  <XCircle size={16} />
                  <span>{selectedDoc.error_message}</span>
                </div>
              )}

              {/* Validation Errors & Warnings */}
              {((selectedDoc.validation_errors?.length > 0) ||
                (selectedDoc.validation_warnings?.length > 0)) && (
                <div className="validation-box">
                  <h4><AlertTriangle size={14} /> Validation Feedback</h4>
                  <ul>
                    {selectedDoc.validation_errors?.map((e, i) => (
                      <li key={`err-${i}`} className="val-error">• {e}</li>
                    ))}
                    {selectedDoc.validation_warnings?.map((w, i) => (
                      <li key={`warn-${i}`} className="val-warn">• {w}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Active Tab Content */}
              {viewTab === 'details' && (
                <div className="form-grid">
                  {[
                    { label: 'Invoice Number', key: 'invoice_number' },
                    { label: 'Invoice Date', key: 'invoice_date' },
                    { label: 'Supplier Name', key: 'supplier_name' },
                    { label: 'Customer Name', key: 'customer_name' },
                    { label: 'Currency', key: 'currency' },
                    { label: 'Subtotal', key: 'subtotal', type: 'number' },
                    { label: 'Tax', key: 'tax', type: 'number' },
                    { label: 'Total', key: 'total', type: 'number' },
                  ].map((field) => (
                    <div className="form-group" key={field.key}>
                      <label>{field.label}</label>
                      {isEditing ? (
                        <input
                          type={field.type || 'text'}
                          value={editForm[field.key]}
                          onChange={(e) =>
                            setEditForm({ ...editForm, [field.key]: e.target.value })
                          }
                        />
                      ) : (
                        <div className="readonly-field">
                          {editForm[field.key] !== '' ? editForm[field.key] : '—'}
                        </div>
                      )}
                    </div>
                  ))}
                  <div className="meta-row">
                    <span><strong>Method:</strong> {selectedDoc.extraction_method || 'N/A'}</span>
                    <span><strong>Pages:</strong> {selectedDoc.page_count || 1}</span>
                    <span>
                      <strong>Time:</strong>{' '}
                      {selectedDoc.processing_time_sec != null
                        ? `${selectedDoc.processing_time_sec}s`
                        : 'N/A'}
                    </span>
                  </div>
                </div>
              )}

              {viewTab === 'json' && (
                <pre className="code-block">
                  {JSON.stringify(selectedDoc.extracted_json || {}, null, 2)}
                </pre>
              )}

              {viewTab === 'raw' && (
                <pre className="code-block raw-text">
                  {selectedDoc.raw_text || 'No raw text extracted.'}
                </pre>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

// Reusable status badge component
function StatusBadge({ status }) {
  const config = {
    completed: { icon: CheckCircle2, label: 'Completed', cls: 'status-completed' },
    pending: { icon: Clock, label: 'Pending', cls: 'status-pending' },
    processing: { icon: RefreshCw, label: 'Processing', cls: 'status-processing' },
    failed: { icon: XCircle, label: 'Failed', cls: 'status-failed' },
  };
  const { icon: Icon, label, cls } = config[status] || config.pending;
  return (
    <span className={`status-badge ${cls}`}>
      <Icon size={12} className={status === 'processing' ? 'spin' : ''} />
      {label}
    </span>
  );
}