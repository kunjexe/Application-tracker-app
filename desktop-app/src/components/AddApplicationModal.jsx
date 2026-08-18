import React, { useState } from "react";
import { api } from "../api.js";

const STATUS_OPTIONS = ["applied", "phone_screen", "interviewing", "offer", "rejected", "withdrawn"];
const SOURCE_OPTIONS = ["job_board", "referral", "company_site", "recruiter", "other"];

export default function AddApplicationModal({ onClose, onCreated }) {
  const [companyName, setCompanyName] = useState("");
  const [roleTitle, setRoleTitle] = useState("");
  const [status, setStatus] = useState("applied");
  const [source, setSource] = useState("job_board");
  const [jobUrl, setJobUrl] = useState("");
  const [appliedDate, setAppliedDate] = useState(new Date().toISOString().slice(0, 10));
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      // Find or create the company first, since Application requires a company id.
      const companies = await api.getCompanies();
      let company = companies.find((c) => c.name.toLowerCase() === companyName.trim().toLowerCase());
      if (!company) {
        company = await api.createCompany(companyName.trim());
      }

      await api.createApplication({
        company: company.id,
        role_title: roleTitle.trim(),
        status,
        source,
        job_url: jobUrl.trim(),
        applied_date: appliedDate,
      });

      onCreated();
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="detail-overlay" onClick={onClose}>
      <div className="detail-panel" onClick={(e) => e.stopPropagation()}>
        <button className="close-btn" onClick={onClose}>×</button>
        <h2>Add application</h2>

        <form onSubmit={handleSubmit} className="add-form">
          <label>
            Company
            <input value={companyName} onChange={(e) => setCompanyName(e.target.value)} required />
          </label>
          <label>
            Role title
            <input value={roleTitle} onChange={(e) => setRoleTitle(e.target.value)} required />
          </label>
          <label>
            Status
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              {STATUS_OPTIONS.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </label>
          <label>
            Source
            <select value={source} onChange={(e) => setSource(e.target.value)}>
              {SOURCE_OPTIONS.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </label>
          <label>
            Job posting URL
            <input value={jobUrl} onChange={(e) => setJobUrl(e.target.value)} placeholder="optional" />
          </label>
          <label>
            Applied date
            <input type="date" value={appliedDate} onChange={(e) => setAppliedDate(e.target.value)} required />
          </label>

          {error && <p className="error">{error}</p>}

          <button type="submit" disabled={saving}>
            {saving ? "Saving..." : "Add application"}
          </button>
        </form>
      </div>
    </div>
  );
}
