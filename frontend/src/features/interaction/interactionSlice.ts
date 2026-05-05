import { createSlice, PayloadAction } from "@reduxjs/toolkit";

export interface InteractionForm {
  hcp_id: number | null;
  hcp_name: string;
  type: string;
  date: string;
  time: string;
  attendees: string;
  topics: string;
  materials: string;
  samples: string;
  sentiment: "Positive" | "Neutral" | "Negative";
  outcomes: string;
  follow_ups: string;
  ai_suggestions: string[];
  last_saved_id: number | null;
}

const initialState: InteractionForm = {
  hcp_id: null,
  hcp_name: "",
  type: "Meeting",
  date: new Date().toISOString().slice(0, 10),
  time: new Date().toTimeString().slice(0, 5),
  attendees: "",
  topics: "",
  materials: "",
  samples: "",
  sentiment: "Neutral",
  outcomes: "",
  follow_ups: "",
  ai_suggestions: [],
  last_saved_id: null,
};

const slice = createSlice({
  name: "interaction",
  initialState,
  reducers: {
    setField<K extends keyof InteractionForm>(
      state: InteractionForm,
      action: PayloadAction<{ key: K; value: InteractionForm[K] }>
    ) {
      state[action.payload.key] = action.payload.value;
    },
    prefillFromAI(state, action: PayloadAction<Partial<InteractionForm>>) {
      Object.assign(state, action.payload);
    },
    setSuggestions(state, action: PayloadAction<string[]>) {
      state.ai_suggestions = action.payload;
    },
    setSavedId(state, action: PayloadAction<number | null>) {
      state.last_saved_id = action.payload;
    },
    reset() {
      return initialState;
    },
  },
});

export const { setField, prefillFromAI, setSuggestions, setSavedId, reset } = slice.actions;
export default slice.reducer;
