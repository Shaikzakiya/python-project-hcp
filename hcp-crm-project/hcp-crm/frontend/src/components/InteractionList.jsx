import React from "react";
import { useSelector } from "react-redux";

export default function InteractionList() {
  const { interactions } = useSelector((s) => s.interactions);

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Recent Interactions</h3>
      {interactions.length === 0 && <p style={{ color: "#8A8FA3" }}>No interactions logged yet.</p>}
      {interactions.map((it) => (
        <div className="interaction-item" key={it.id}>
          <span className={`pill ${it.sentiment}`}>{it.sentiment}</span>
          <span className="pill neutral">{it.interaction_type}</span>
          <span style={{ fontSize: 12, color: "#8A8FA3" }}>
            {new Date(it.created_at).toLocaleString()} · via {it.source}
          </span>
          <p style={{ margin: "8px 0 4px" }}>{it.summary || it.notes}</p>
          {it.products_discussed && it.products_discussed.length > 0 && (
            <p style={{ fontSize: 12, color: "#5B5F73" }}>
              Products: {it.products_discussed.join(", ")}
            </p>
          )}
          {it.follow_up_date && (
            <p style={{ fontSize: 12, color: "#2D5BFF" }}>
              Follow-up: {new Date(it.follow_up_date).toLocaleDateString()} — {it.follow_up_notes}
            </p>
          )}
        </div>
      ))}
    </div>
  );
}
