import React, { useState } from "react";
import { useDispatch } from "react-redux";
import { createInteraction, fetchInteractions } from "../store/interactionsSlice";

export default function StructuredForm({ hcpId }) {
  const dispatch = useDispatch();
  const [notes, setNotes] = useState("");
  const [interactionType, setInteractionType] = useState("visit");
  const [followUpDate, setFollowUpDate] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!notes.trim() || !hcpId) return;
    setSubmitting(true);
    await dispatch(createInteraction({
      hcp_id: hcpId,
      interaction_type: interactionType,
      notes,
      follow_up_date: followUpDate ? new Date(followUpDate).toISOString() : null,
      source: "form",
    }));
    setNotes("");
    setFollowUpDate("");
    setSubmitting(false);
    dispatch(fetchInteractions(hcpId));
  };

  return (
    <form onSubmit={handleSubmit}>
      <label>Interaction Type</label>
      <select value={interactionType} onChange={(e) => setInteractionType(e.target.value)}>
        <option value="visit">In-person visit</option>
        <option value="call">Phone call</option>
        <option value="email">Email</option>
        <option value="event">Event / Conference</option>
        <option value="sample_drop">Sample drop</option>
      </select>

      <label>Interaction Notes</label>
      <textarea
        placeholder="e.g. Met Dr. Sharma at her clinic. Discussed Cardiozan dosing for elderly patients. She requested samples and a follow-up call next week."
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
      />

      <label>Follow-up Date (optional)</label>
      <input type="date" value={followUpDate} onChange={(e) => setFollowUpDate(e.target.value)} />

      <button className="btn-primary" type="submit" disabled={submitting || !notes.trim()}>
        {submitting ? "Logging via AI…" : "Log Interaction"}
      </button>
      <p style={{ fontSize: 12, color: "#8A8FA3", marginTop: 10 }}>
        Your notes are automatically summarized, and products/topics/sentiment are
        extracted by the AI agent (same LangGraph tool used by the chat interface).
      </p>
    </form>
  );
}
