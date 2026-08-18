import React, { useEffect, useState } from "react";
import { api, logout } from "../api.js";
import ApplicationDetail from "./ApplicationDetail.jsx";
import AddApplicationModal from "./AddApplicationModal.jsx";

const STATUS_COLUMNS = [
  { key: "applied", label: "Applied" },
  { key: "phone_screen", label: "Phone Screen" },
  { key: "interviewing", label: "Interviewing" },
  { key: "offer", label: "Offer" },
  { key: "rejected", label: "Rejected" },
];

export default function Dashboard({ apiBaseUrl, onLoggedOut }) {
  const [applications, setApplications] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [showAddModal, setShowAddModal] = useState(false);

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      const [apps, s] = await Promise.all([api.getApplications(), api.getStats()]);
      setApplications(apps);
      setStats(s);
    } catch (err) {
      if (err.message === "SESSION_EXPIRED") {
        onLoggedOut();
        return;
      }
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  function connectGmail() {
    window.desktop.openExternal(`${apiBaseUrl}/gmail/connect/`);
  }

  async function handleLogout() {
    await logout();
    onLoggedOut();
  }

  return (
    <div className="dashboard">
      <header>
        <h1>Job Applications</h1>
        <div className="actions">
          <button onClick={() => setShowAddModal(true)}>+ Add</button>
          <button onClick={connectGmail}>Connect Gmail</button>
          <button onClick={refresh} disabled={loading}>
            {loading ? "Refreshing..." : "Refresh"}
          </button>
          <button className="secondary" onClick={handleLogout}>Log out</button>
        </div>
      </header>

      {error && <p className="error">{error}</p>}

      {stats && (
        <div className="stats-bar">
          <span>Total: {stats.total}</span>
          {Object.entries(stats.by_status).map(([status, count]) => (
            <span key={status}>{status}: {count}</span>
          ))}
        </div>
      )}

      <div className="kanban">
        {STATUS_COLUMNS.map((col) => (
          <div key={col.key} className="kanban-column">
            <h2>{col.label}</h2>
            {applications
              .filter((a) => a.status === col.key)
              .map((a) => (
                <div key={a.id} className="app-card" onClick={() => setSelectedId(a.id)}>
                  <strong>{a.role_title}</strong>
                  <div>{a.company_name}</div>
                  <div className="muted">{a.applied_date}</div>
                </div>
              ))}
          </div>
        ))}
      </div>

      {selectedId && (
        <ApplicationDetail
          applicationId={selectedId}
          onClose={() => setSelectedId(null)}
          onChanged={refresh}
        />
      )}

      {showAddModal && (
        <AddApplicationModal onClose={() => setShowAddModal(false)} onCreated={refresh} />
      )}
    </div>
  );
}
