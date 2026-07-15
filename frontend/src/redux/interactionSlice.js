import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import axios from 'axios';

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// Helper to get today's date formatted as YYYY-MM-DD
const getTodayString = () => {
  const today = new Date();
  const year = today.getFullYear();
  const month = String(today.getMonth() + 1).padStart(2, '0');
  const day = String(today.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
};

const initialFormState = {
  hcp_id: '',
  interaction_type: 'Meeting',
  interaction_date: getTodayString(),
  interaction_time: '',
  attendees: [],
  topics_discussed: '',
  materials_shared: [],
  samples_distributed: [],
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
  ai_summary: '',
};

export const fetchHCPs = createAsyncThunk('interaction/fetchHCPs', async (_, { rejectWithValue }) => {
  try {
    const response = await axios.get(`${apiBaseUrl}/api/hcps`);
    return response.data;
  } catch (error) {
    return rejectWithValue(error.response?.data?.detail || 'Failed to fetch HCPs');
  }
});

export const saveInteraction = createAsyncThunk('interaction/save', async (formData, { rejectWithValue }) => {
  try {
    // Normalize format
    const payload = {
      ...formData,
      hcp_id: parseInt(formData.hcp_id),
      interaction_time: formData.interaction_time || null,
      attendees: Array.isArray(formData.attendees) ? formData.attendees : [],
      materials_shared: Array.isArray(formData.materials_shared) ? formData.materials_shared : [],
      samples_distributed: (formData.samples_distributed || []).map(s => ({
        name: s.name,
        quantity: parseInt(s.quantity) || 0
      }))
    };
    const response = await axios.post(`${apiBaseUrl}/api/interactions`, payload);
    return response.data;
  } catch (error) {
    return rejectWithValue(error.response?.data?.detail || 'Failed to save interaction');
  }
});

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    form: { ...initialFormState },
    hcps: [],
    loading: false,
    saveStatus: 'idle', // 'idle' | 'loading' | 'success' | 'failed'
    error: null,
  },
  reducers: {
    setFormField: (state, action) => {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    clearForm: (state) => {
      state.form = { ...initialFormState, interaction_date: getTodayString() };
      state.saveStatus = 'idle';
      state.error = null;
    },
    syncAIData: (state, action) => {
      const aiData = action.payload;
      if (!aiData) return;

      // Merge AI extracted data into form
      if (aiData.hcp_id !== undefined && aiData.hcp_id !== null) {
        state.form.hcp_id = String(aiData.hcp_id);
      }
      if (aiData.interaction_type) {
        state.form.interaction_type = aiData.interaction_type;
      }
      if (aiData.topics_discussed) {
        state.form.topics_discussed = aiData.topics_discussed;
      }
      if (aiData.materials_shared) {
        state.form.materials_shared = aiData.materials_shared;
      }
      if (aiData.samples_distributed) {
        state.form.samples_distributed = aiData.samples_distributed;
      }
      if (aiData.sentiment) {
        // Ensure first letter capitalized
        const sent = aiData.sentiment.charAt(0).toUpperCase() + aiData.sentiment.slice(1).toLowerCase();
        if (['Positive', 'Neutral', 'Negative'].includes(sent)) {
          state.form.sentiment = sent;
        }
      }
      if (aiData.interaction_date) {
        state.form.interaction_date = aiData.interaction_date;
      }
      if (aiData.interaction_time) {
        state.form.interaction_time = String(aiData.interaction_time).slice(0, 5);
      }
      if (aiData.follow_up_actions) {
        state.form.follow_up_actions = aiData.follow_up_actions;
      }
      if (aiData.outcomes) {
        state.form.outcomes = aiData.outcomes;
      }
      if (aiData.ai_summary) {
        state.form.ai_summary = aiData.ai_summary;
      }
    },
    setSaveStatus: (state, action) => {
      state.saveStatus = action.payload;
    }
  },
  extraReducers: (builder) => {
    builder
      // Fetch HCPs
      .addCase(fetchHCPs.pending, (state) => {
        state.loading = true;
      })
      .addCase(fetchHCPs.fulfilled, (state, action) => {
        state.loading = false;
        state.hcps = action.payload;
      })
      .addCase(fetchHCPs.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Save Interaction
      .addCase(saveInteraction.pending, (state) => {
        state.saveStatus = 'loading';
      })
      .addCase(saveInteraction.fulfilled, (state, action) => {
        state.saveStatus = 'success';
        // Clear form or update fields if necessary
      })
      .addCase(saveInteraction.rejected, (state, action) => {
        state.saveStatus = 'failed';
        state.error = action.payload;
      });
  },
});

export const { setFormField, clearForm, syncAIData, setSaveStatus } = interactionSlice.actions;
export default interactionSlice.reducer;
