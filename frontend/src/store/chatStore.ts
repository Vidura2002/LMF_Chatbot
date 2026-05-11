import { create } from 'zustand';
import type { ChatMessage } from '../types';

function genId() {
  return crypto.randomUUID();
}

interface ChatStore {
  messages: ChatMessage[];
  sessionId: string;
  isLoading: boolean;
  addUserMessage: (content: string) => string;
  addLoadingMessage: () => string;
  resolveMessage: (id: string, response: Omit<ChatMessage, 'id' | 'role' | 'timestamp'>) => void;
  failMessage: (id: string, error: string) => void;
  clearChat: () => void;
  newSession: () => void;
}

export const useChatStore = create<ChatStore>((set) => ({
  messages: [],
  sessionId: genId(),
  isLoading: false,

  addUserMessage: (content) => {
    const id = genId();
    set((state) => ({
      messages: [
        ...state.messages,
        { id, role: 'user', content, timestamp: new Date() },
      ],
    }));
    return id;
  },

  addLoadingMessage: () => {
    const id = genId();
    set((state) => ({
      isLoading: true,
      messages: [
        ...state.messages,
        {
          id, role: 'assistant', content: '', timestamp: new Date(), isLoading: true,
        },
      ],
    }));
    return id;
  },

  resolveMessage: (id, response) => {
    set((state) => ({
      isLoading: false,
      messages: state.messages.map((m) =>
        m.id === id
          ? {
              ...m,
              ...response,
              isLoading: false,
              timestamp: new Date(),
            }
          : m,
      ),
    }));
  },

  failMessage: (id, error) => {
    set((state) => ({
      isLoading: false,
      messages: state.messages.map((m) =>
        m.id === id
          ? {
              ...m,
              content: error,
              isLoading: false,
              timestamp: new Date(),
            }
          : m,
      ),
    }));
  },

  clearChat: () => set({ messages: [] }),

  newSession: () =>
    set({ messages: [], sessionId: genId(), isLoading: false }),
}));
