import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import axios from 'axios';
import { syncAIData, setFormField } from './interactionSlice';

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const generateSessionId = () => `session-${Math.random().toString(36).substr(2, 9)}`;

export const sendMessageToAgent = createAsyncThunk(
  'chat/sendMessage',
  async ({ message, sessionId }, { dispatch, rejectWithValue }) => {
    try {
      const response = await axios.post(`${apiBaseUrl}/api/agent/chat`, {
        message,
        session_id: sessionId
      });
      
      const agentRes = response.data;
      
      // If AI extracted interaction details, sync them to the form on the LEFT
      if (agentRes.interaction_data && Object.keys(agentRes.interaction_data).length > 0) {
        dispatch(syncAIData(agentRes.interaction_data));
      }
      
      // If a tool was executed and returned success (e.g. edit_interaction), let's reflect edits
      if (agentRes.tool_used === 'EDIT_INTERACTION' && agentRes.interaction_data?.updates) {
        const updates = agentRes.interaction_data.updates;
        Object.entries(updates).forEach(([field, val]) => {
          dispatch(setFormField({ field, value: val }));
        });
      }
      
      return agentRes;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to communicate with AI Assistant');
    }
  }
);

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    messages: [
      {
        id: 'initial',
        sender: 'assistant',
        text: 'Describe your HCP interaction naturally. I can extract meeting details, identify sentiment, suggest follow-ups, and log the interaction.',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }
    ],
    sessionId: generateSessionId(),
    loading: false,
    pendingConfirmation: false,
    lastToolUsed: null,
    error: null,
  },
  reducers: {
    clearChat: (state) => {
      state.messages = [
        {
          id: 'initial',
          sender: 'assistant',
          text: 'Describe your HCP interaction naturally. I can extract meeting details, identify sentiment, suggest follow-ups, and log the interaction.',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ];
      state.pendingConfirmation = false;
      state.lastToolUsed = null;
      state.error = null;
    },
    addLocalUserMessage: (state, action) => {
      state.messages.push({
        id: `msg-${Date.now()}`,
        sender: 'user',
        text: action.payload,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      });
    },
    addLocalSystemMessage: (state, action) => {
      state.messages.push({
        id: `msg-${Date.now()}`,
        sender: 'system',
        text: action.payload,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      });
      state.pendingConfirmation = false;
    },
    setPendingConfirmation: (state, action) => {
      state.pendingConfirmation = action.payload;
    }
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessageToAgent.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(sendMessageToAgent.fulfilled, (state, action) => {
        state.loading = false;
        const agentRes = action.payload;
        
        state.messages.push({
          id: `msg-${Date.now()}`,
          sender: 'assistant',
          text: agentRes.message,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        });
        
        state.pendingConfirmation = agentRes.requires_confirmation;
        state.lastToolUsed = agentRes.tool_used;
        
        if (agentRes.error) {
          state.error = agentRes.error;
        }
      })
      .addCase(sendMessageToAgent.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
        state.messages.push({
          id: `msg-${Date.now()}`,
          sender: 'system',
          text: `Error: ${action.payload}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        });
      });
  },
});

export const { clearChat, addLocalUserMessage, addLocalSystemMessage, setPendingConfirmation } = chatSlice.actions;
export default chatSlice.reducer;
