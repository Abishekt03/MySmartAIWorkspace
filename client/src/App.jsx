import { useState, useRef, useEffect } from "react";
import "./App.css";
import { auth, googleProvider } from "./firebase";
import { signInWithPopup, signOut, onAuthStateChanged } from "firebase/auth";
const API_URL = import.meta.env.VITE_API_URL;

function App() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [activeTab, setActiveTab] = useState("chat");
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadMessage, setUploadMessage] = useState("");
  const [documents, setDocuments] = useState([]);
  const [documentsLoading, setDocumentsLoading] = useState(false);
  const [updatingDocumentId, setUpdatingDocumentId] = useState(null);
  const bottomRef = useRef(null);
  const fileInputRef = useRef(null);
  const updateFileRef = useRef(null);
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, (currentUser) => {
      setUser(currentUser);
      setAuthLoading(false);
    });

    return () => unsubscribe();
  }, []);

  const handleLogin = async () => {
    try {
      await signInWithPopup(auth, googleProvider);
    } catch (error) {
      console.error("Login failed:", error);
      alert("Google login failed. Please try again.");
    }
  };

  const handleLogout = async () => {
    await signOut(auth);
  };

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "nearest",
    });
  }, [messages, loading]);

  const askAI = async () => {
    const userQuestion = question.trim();

    if (!userQuestion || loading) return;

    // Display user's question
    setMessages((prev) => [
      ...prev,
      {
        role: "user",
        content: userQuestion,
      },
    ]);

    setQuestion("");
    setLoading(true);

    try {
      // Send question to FastAPI
      const response = await fetch(`${API_URL}/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(await getAuthHeaders()),
        },
        body: JSON.stringify({
          question: userQuestion,
        }),
      });

      if (!response.ok) {
        throw new Error(`Server error (${response.status})`);
      }

      const data = await response.json();

      // Display AI answer and sources
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.answer || "No answer was returned.",
          sources: data.sources || [],
        },
      ]);
    } catch (error) {
      // Display error message
      setMessages((prev) => [
        ...prev,
        {
          role: "error",
          content: `Unable to get a response. ${error.message}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    askAI();
  };

  const handleFile = (file) => {
    if (!file) return;
    setSelectedFile(file);
    setUploadMessage("");
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    setUploadMessage("Uploading and processing document...");

    try {
      const formData = new FormData();

      formData.append("file", selectedFile);

      const response = await fetch(`${API_URL}/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Document upload failed.");
      }

      setUploadMessage(
        `Successfully uploaded ${data.filename}. ${data.chunks_stored} chunks stored in ChromaDB.`,
      );

      setSelectedFile(null);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      await fetchDocuments();
    } catch (error) {
      setUploadMessage(`Error: ${error.message}`);
    }
  };
  const fetchDocuments = async () => {
    setDocumentsLoading(true);

    try {
      const response = await fetch(`${API_URL}/documents`, {
        headers: await getAuthHeaders(),
      });

      if (!response.ok) {
        throw new Error("Unable to fetch documents");
      }

      const data = await response.json();

      setDocuments(data.documents || []);
    } catch (error) {
      console.error("Document fetch failed:", error);
    } finally {
      setDocumentsLoading(false);
    }
  };
  useEffect(() => {
    if (activeTab === "documents") {
      fetchDocuments();
    }
  }, [activeTab]);
  const handleDelete = async (documentId) => {
    const confirmed = window.confirm(
      "Are you sure you want to delete this document?",
    );

    if (!confirmed) return;

    try {
      const response = await fetch(
        `${API_URL}/documents/${encodeURIComponent(documentId)}`,
        {
          method: "DELETE",
          headers: await getAuthHeaders(),
        },
      );

      if (!response.ok) {
        throw new Error("Failed to delete document.");
      }

      await fetchDocuments();
    } catch (error) {
      alert(error.message);
    }
  };
  const handleUpdate = async (file) => {
    if (!file || !updatingDocumentId) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(
        `${API_URL}/documents/${encodeURIComponent(updatingDocumentId)}`,
        {
          method: "PUT",
          headers: await getAuthHeaders(),
          body: formData,
        },
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Document update failed.");
      }

      alert("Document updated successfully!");

      await fetchDocuments();
    } catch (error) {
      alert(error.message);
    } finally {
      setUpdatingDocumentId(null);

      if (updateFileRef.current) {
        updateFileRef.current.value = "";
      }
    }
  };

  const getAuthHeaders = async () => {
    const currentUser = auth.currentUser;

    if (!currentUser) {
      throw new Error("Please sign in first.");
    }

    const token = await currentUser.getIdToken();

    return {
      Authorization: `Bearer ${token}`,
    };
  };

  if (authLoading) {
    return <div className="auth-loading">Loading...</div>;
  }

  if (!user) {
    return (
      <div className="login-page">
        <div className="login-card">
          <h1>MySmartAIWorkspace</h1>
          <p>Your intelligent knowledge companion</p>

          <button onClick={handleLogin}>Continue with Google</button>
        </div>
      </div>
    );
  }
  return (
    <div className="app-shell">
      {sidebarOpen && (
        <div className="mobile-overlay" onClick={() => setSidebarOpen(false)} />
      )}

      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon">✦</div>
          <div>
            <strong>MySmartAI</strong>
            <span>Workspace</span>
            <button onClick={handleLogout} className="logout-btn">
              Sign Out
            </button>
          </div>
        </div>

        <div className="sidebar-label">WORKSPACE</div>

        <nav className="sidebar-nav">
          <button
            className={activeTab === "chat" ? "nav-active" : ""}
            onClick={() => {
              setActiveTab("chat");
              setSidebarOpen(false);
            }}
          >
            <span>◈</span> AI Assistant
          </button>

          <button
            className={activeTab === "documents" ? "nav-active" : ""}
            onClick={() => {
              setActiveTab("documents");
              setSidebarOpen(false);
            }}
          >
            <span>▤</span> Knowledge Base
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="status-indicator">
            <span className="status-dot" />
            Gemini-powered workspace
          </div>
          <div className="sidebar-footer">
            MySmartAIWorkspace
            <span>GenAI Learning Project</span>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              ☰
            </button>
            <div>
              <h2>
                {activeTab === "chat" ? "AI Assistant" : "Knowledge Base"}
              </h2>
              <p>
                {activeTab === "chat"
                  ? "Your intelligent knowledge companion"
                  : "Manage your knowledge documents"}
              </p>
            </div>
          </div>

          <div className="topbar-badge">
            <span className="badge-dot" />
            RAG Workspace
          </div>
        </header>

        {activeTab === "chat" ? (
          <div className="chat-layout">
            <div className="chat-content">
              {messages.length === 0 ? (
                <div className="welcome-section">
                  <div className="eyebrow">YOUR AI WORKSPACE</div>
                  <h1>
                    What can I help you <span>explore?</span>
                  </h1>
                  <p className="welcome-description">
                    Ask questions about your company documents, explore
                    policies, and discover information with AI-powered search.
                  </p>
                </div>
              ) : (
                <div className="messages-list" aria-live="polite">
                  {messages.map((message, index) => (
                    <div key={index} className={`message-row ${message.role}`}>
                      <div className="message-avatar">
                        {message.role === "user" ? "U" : "✦"}
                      </div>
                      <div className="message-body">
                        <div className="message-author">
                          {message.role === "user" ? "You" : "MySmartAI"}
                        </div>
                        <div className="message-text">{message.content}</div>
                        {message.sources?.length > 0 && (
                          <div className="message-sources">
                            <strong>Sources:</strong>

                            {message.sources.map((source, index) => (
                              <span key={index} className="source-badge">
                                📄 {source}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}

                  {loading && (
                    <div className="message-row assistant">
                      <div className="message-avatar">✦</div>
                      <div className="message-body">
                        <div className="message-author">MySmartAI</div>
                        <div className="typing-indicator">
                          <span />
                          <span />
                          <span />
                        </div>
                      </div>
                    </div>
                  )}
                  <div ref={bottomRef} />
                </div>
              )}
            </div>

            <div className="composer-wrapper">
              <form className="composer" onSubmit={handleSubmit}>
                <textarea
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      askAI();
                    }
                  }}
                  placeholder="Ask anything about your documents..."
                  rows={2}
                  aria-label="Your question"
                />
                <div className="composer-bottom">
                  <span>✦ Powered by Gemini AI</span>
                  <button
                    type="submit"
                    disabled={loading || !question.trim()}
                    className="send-btn"
                  >
                    {loading ? "Thinking..." : "Send ↗"}
                  </button>
                </div>
              </form>
              <p className="composer-note">
                AI responses may contain inaccuracies. Verify important
                information.
              </p>
            </div>
          </div>
        ) : (
          <section className="documents-page">
            {/* Hidden input for updating existing documents */}
            <input
              type="file"
              ref={updateFileRef}
              accept=".pdf,.txt"
              hidden
              onChange={(e) => handleUpdate(e.target.files[0])}
            />
            <div className="page-heading">
              <div className="eyebrow">KNOWLEDGE MANAGEMENT</div>
              <h1>Your Knowledge Base</h1>
              <p>
                Prepare documents to make your AI assistant more knowledgeable.
              </p>
            </div>

            <div
              className="upload-zone"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                handleFile(e.dataTransfer.files[0]);
              }}
            >
              <div className="upload-icon">⇧</div>
              <h3>Upload your documents</h3>
              <p>Drag and drop a file here, or browse your computer.</p>
              <span className="file-types">PDF, TXT, DOCX</span>
              <input
                type="file"
                ref={fileInputRef}
                accept=".pdf,.txt,.docx"
                hidden
                onChange={(e) => handleFile(e.target.files[0])}
              />
              <button
                type="button"
                className="browse-btn"
                onClick={() => fileInputRef.current?.click()}
              >
                Browse files
              </button>
            </div>
            <div className="documents-list-section">
              <div className="documents-list-header">
                <h3>Uploaded Documents</h3>
                <span>{documents.length} documents</span>
              </div>

              {documentsLoading ? (
                <p className="documents-empty">Loading documents...</p>
              ) : documents.length === 0 ? (
                <p className="documents-empty">No documents uploaded yet.</p>
              ) : (
                <div className="documents-list">
                  {documents.map((document) => (
                    <div key={document.document_id} className="document-item">
                      <div className="document-file-icon">▤</div>

                      <div className="document-info">
                        <strong>{document.filename}</strong>
                        <span>Indexed in Knowledge Base</span>
                      </div>

                      <div className="document-actions">
                        <span className="document-status">Indexed</span>
                        <button
                          type="button"
                          className="update-document-btn"
                          onClick={() => {
                            setUpdatingDocumentId(document.document_id);
                            updateFileRef.current?.click();
                          }}
                        >
                          Update
                        </button>
                        <button
                          type="button"
                          className="delete-document-btn"
                          onClick={() => handleDelete(document.document_id)}
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            {selectedFile && (
              <div className="selected-file">
                <div>
                  <strong>▤ {selectedFile.name}</strong>
                  <span>{(selectedFile.size / 1024).toFixed(1)} KB</span>
                </div>
                <button type="button" onClick={handleUpload}>
                  Upload document
                </button>
              </div>
            )}

            {uploadMessage && (
              <p className="upload-message" role="status">
                {uploadMessage}
              </p>
            )}

            <div className="info-card">
              <div className="info-icon">ⓘ</div>
              <div>
                <strong>Document ingestion is coming next</strong>
                <p>
                  The upload interface is ready. Next, we'll connect it to
                  FastAPI so files can be processed, embedded, and stored in
                  ChromaDB.
                </p>
              </div>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
