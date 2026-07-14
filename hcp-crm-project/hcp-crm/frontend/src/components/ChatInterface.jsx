import React, { useState, useRef, useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { v4 as uuidv4 } from "uuid";
import { addUserChatMessage, sendChatMessage, fetchInteractions } from "../store/interactionsSlice";

const sessionId = uuidv4();

export default function ChatInterface({ hcpId }) {
  const dispatch = useDispatch();
  const { chatMessages, status } = useSelector((s) => s.interactions);
  const [input, setInput] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [chatMessages]);

  const handleSend = async () => {
    if (!input.trim()) return;
    const message = input;
    setInput("");
    dispatch(addUserChatMessage(message));
    const result = await dispatch(sendChatMessage({ sessionId, message, hcpId, repId: "rep-001" }));
    if (result.payload?.tool_calls?.includes("log_interaction") ||
        result.payload?.tool_calls?.includes("edit_interaction")) {
      dispatch(fetchInteractions(hcpId));
    }
  };

  return (
    <div>
      <div className="chat-window" ref={scrollRef}>
        {chatMessages.length === 0 && (
          <div className="msg assistant">
            Hi! Tell me about a visit or call — e.g. "Just spoke with Dr. Verma about
            Metforlin dosing, he was very positive, follow up in 10 days" — and I'll log
            it for you. You can also ask me to edit a past entry, pull an HCP's history,
            schedule a follow-up, or prep you for your next visit.
          </div>
        )}
        {chatMessages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            {m.content}
            {m.toolCalls && m.toolCalls.length > 0 && (
              <div>
                {m.toolCalls.map((t, j) => (
                  <span key={j} className="tool-tag">{t}</span>
                ))}
              </div>
            )}
          </div>
        ))}
        {status === "loading" && <div className="msg assistant">Thinking…</div>}
      </div>
      <div className="chat-input-row">
        <input
          value={input}
          placeholder="Type a message…"
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSend()}
        />
        <button className="btn-primary" onClick={handleSend} disabled={status === "loading"}>
          Send
        </button>
      </div>
    </div>
  );
}
