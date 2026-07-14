import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../api/api";

export const fetchHCPs = createAsyncThunk("interactions/fetchHCPs", async () => {
  const res = await api.get("/api/interactions/hcps");
  return res.data;
});

export const fetchInteractions = createAsyncThunk(
  "interactions/fetchInteractions",
  async (hcpId) => {
    const res = await api.get("/api/interactions", { params: hcpId ? { hcp_id: hcpId } : {} });
    return res.data;
  }
);

export const createInteraction = createAsyncThunk(
  "interactions/createInteraction",
  async (payload) => {
    const res = await api.post("/api/interactions", payload);
    return res.data;
  }
);

export const sendChatMessage = createAsyncThunk(
  "interactions/sendChatMessage",
  async ({ sessionId, message, hcpId, repId }) => {
    const res = await api.post("/api/chat", {
      session_id: sessionId,
      message,
      hcp_id: hcpId,
      rep_id: repId,
    });
    return res.data;
  }
);

const interactionsSlice = createSlice({
  name: "interactions",
  initialState: {
    hcps: [],
    selectedHcpId: null,
    interactions: [],
    chatMessages: [], // {role: 'user'|'assistant', content, toolCalls}
    status: "idle",
    error: null,
  },
  reducers: {
    setSelectedHcp(state, action) {
      state.selectedHcpId = action.payload;
    },
    addUserChatMessage(state, action) {
      state.chatMessages.push({ role: "user", content: action.payload });
    },
    resetChat(state) {
      state.chatMessages = [];
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHCPs.fulfilled, (state, action) => {
        state.hcps = action.payload;
        if (!state.selectedHcpId && action.payload.length) {
          state.selectedHcpId = action.payload[0].id;
        }
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.interactions = action.payload;
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.interactions.unshift(action.payload);
      })
      .addCase(sendChatMessage.pending, (state) => {
        state.status = "loading";
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.status = "idle";
        state.chatMessages.push({
          role: "assistant",
          content: action.payload.reply,
          toolCalls: action.payload.tool_calls,
        });
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.status = "idle";
        state.error = action.error.message;
        state.chatMessages.push({
          role: "assistant",
          content: "Sorry, something went wrong reaching the AI agent.",
        });
      });
  },
});

export const { setSelectedHcp, addUserChatMessage, resetChat } = interactionsSlice.actions;
export default interactionsSlice.reducer;
