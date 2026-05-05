import { createSlice, PayloadAction } from "@reduxjs/toolkit";

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  tool_calls?: { name: string; args: any }[];
}

interface ChatState {
  messages: ChatMessage[];
  input: string;
  loading: boolean;
}

const initialState: ChatState = {
  messages: [],
  input: "",
  loading: false,
};

const slice = createSlice({
  name: "chat",
  initialState,
  reducers: {
    setInput(state, action: PayloadAction<string>) {
      state.input = action.payload;
    },
    addMessage(state, action: PayloadAction<ChatMessage>) {
      state.messages.push(action.payload);
    },
    setLoading(state, action: PayloadAction<boolean>) {
      state.loading = action.payload;
    },
  },
});

export const { setInput, addMessage, setLoading } = slice.actions;
export default slice.reducer;
