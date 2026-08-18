import React, { useEffect, useState } from "react";
import { api } from "../api.js";

const STATUS_OPTIONS = ["applied", "phone_screen", "interviewing", "offer", "rejected", "withdrawn"];

export default function ApplicationDetail({ applicationId, onClose, onChanged }) {
  const [application, setApplication] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [noteText, setNoteText] = useState("");
  const [savingNote, setSavingNote] = useState(false);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const data = await api.getApplication(applicationId);
      setApplication(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [applicationId]);

  async function handleStatusChange(newStatus) {
    try {
      await api.updateApplicationStatus(applicationId, newStatus);
      await load();
      onChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleAddNote(e) {
    e.preventDefault();
    if (!noteText.trim()) return;
    setSavingNote(true);
    try {
      await api.createInteraction(applicationId, {
        interaction_type: "note",
        date: new Date().toISOString(),
        notes: noteText.trim(),
      });
      setNoteText("");
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingNote(false);
    }
  }

  async function handleDelete() {
    if (!confirm(`Delete "${application.role_title}" at ${application.company_name}? This can't be undone.`)) return;
    try {
      await api.deleteApplication(applicationId);
      onChanged();
      onClose();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="detail-overlay" onClick={onClose}>
      <div className="detail-panel" onClick={(e) => e.stopPropagation()}>
        <button className="close-btn" onClick={onClose}>×</button>

        {loading && <p>Loading...</p>}
        {error && <p className="error">{error}</p>}

        {application && !loading && (
          <>
            <h2>{application.role_title}</h2>
            <p className="muted">{application.company_name}</p>

            <div className="detail-row">
              <label>Status</label>
              <select value={application.status} onChange={(e) => handleStatusChange(e.target.value)}>
                {STATUS_OPTIONS.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>

            <div className="detail-row">
              <label>Applied</label>
              <span>{application.applied_date}</span>
            </div>

            {application.job_url && (
              <div className="detail-row">
                <label>Job posting</label>
                <a href="#" onClick={(e) => { e.preventDefault(); window.desktop.openExternal(application.job_url); }}>
                  {application.job_url}
                </a>
              </div>
            )}

            <h3>Timeline</h3>
            <div className="timeline">
              {application.interactions.length === 0 && <p className="muted">No activity logged yet.</p>}
              {application.interactions.map((i) => (
                <div key={i.id} className="timeline-item">
                  <span className="timeline-type">{i.interaction_type}</span>
                  <span className="timeline-date">{new Date(i.date).toLocaleDateString()}</span>
                  <p>{i.notes}</p>
                </div>
              ))}
            </div>

            <form onSubmit={handleAddNote} className="note-form">
              <input
                type="text"
                placeholder="Add a note..."
                value={noteText}
                onChange={(e) => setNoteText(e.target.value)}
              />
              <button type="submit" disabled={savingNote}>Add</button>
            </form>

            <button className="delete-btn" onClick={handleDelete}>Delete application</button>
          </>
        )}
      </div>
    </div>
  );
}
