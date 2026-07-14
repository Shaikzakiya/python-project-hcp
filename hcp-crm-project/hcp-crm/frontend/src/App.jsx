import React, { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { fetchHCPs, fetchInteractions, setSelectedHcp } from "./store/interactionsSlice";
import StructuredForm from "./components/StructuredForm";
import ChatInterface from "./components/ChatInterface";
import InteractionList from "./components/InteractionList";

export default function App() {
  const dispatch = useDispatch();
  const { hcps, selectedHcpId } = useSelector((s) => s.interactions);
  const [mode, setMode] = useState("form"); // "form" | "chat"

  useEffect(() => {
    dispatch(fetchHCPs());
  }, [dispatch]);

  useEffect(() => {
    if (selectedHcpId) dispatch(fetchInteractions(selectedHcpId));
  }, [dispatch, selectedHcpId]);

  return (
    <div className="app-shell">
      <div className="app-header">
        <h1>Log Interaction — HCP Module</h1>
        <select
          value={selectedHcpId || ""}
          onChange={(e) => dispatch(setSelectedHcp(e.target.value))}
          style={{ width: 220, marginBottom: 0 }}
        >
          {hcps.map((h) => (
            <option key={h.id} value={h.id}>{h.name} · {h.specialty}</option>
          ))}
        </select>
      </div>

      <div className="tabs">
        <button className={`tab-btn ${mode === "form" ? "active" : ""}`} onClick={() => setMode("form")}>
          Structured Form
        </button>
        <button className={`tab-btn ${mode === "chat" ? "active" : ""}`} onClick={() => setMode("chat")}>
          Chat with AI Agent
        </button>
      </div>

      <div className="card">
        {mode === "form" ? (
          <StructuredForm hcpId={selectedHcpId} />
        ) : (
          <ChatInterface hcpId={selectedHcpId} />
        )}
      </div>

      <div className="interaction-list">
        <InteractionList />
      </div>
    </div>
  );
}
