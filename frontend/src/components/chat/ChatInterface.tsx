/**
 * Main AI chat interface component.
 * Handles message sending, streaming indicator, and session management.
 */
import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Send, RefreshCw, Bot, Trash2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { chatApi } from '../../services/api';
import { useChatStore } from '../../store/chatStore';
import { ChatMessageBubble } from './ChatMessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { SuggestedQueries } from './SuggestedQueries';

export function ChatInterface() {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const {
    messages, sessionId, isLoading,
    addUserMessage, addLoadingMessage, resolveMessage, failMessage,
    newSession, clearChat,
  } = useChatStore();

  // Auto-scroll to latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = useCallback(async () => {
    const message = input.trim();
    if (!message || isLoading) return;

    setInput('');
    addUserMessage(message);
    const loadingId = addLoadingMessage();

    try {
      const { data } = await chatApi.sendMessage({ message, sessionId });
      resolveMessage(loadingId, {
        content: data.message,
        intent: data.intent,
        retrievalSource: data.retrievalSource,
        sources: data.sources,
        confidence: data.confidence,
        processingTimeMs: data.processingTimeMs,
      });
    } catch (err: any) {
      const errMsg =
        err?.response?.data?.message || 'Failed to get a response. Please try again.';
      failMessage(loadingId, errMsg);
      toast.error('AI service unavailable');
    }
  }, [input, isLoading, sessionId, addUserMessage, addLoadingMessage, resolveMessage, failMessage]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleNewSession = async () => {
    try {
      await chatApi.clearSession(sessionId);
    } catch { /* silent */ }
    newSession();
    toast.success('New conversation started');
  };

  return (
    <div className="flex flex-col h-full bg-surface">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-surface-border bg-white">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-brand flex items-center justify-center">
            <Bot className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-gray-900">ARIA Chat</h2>
            <p className="text-xs text-gray-500">Policy retrieval & hybrid RAG assistant</p>
          </div>
          <div className="flex items-center gap-1.5 ml-2">
            <div className="w-2 h-2 rounded-full bg-emerald-500" />
            <span className="text-xs text-gray-500">Session Active</span>
          </div>
        </div>
        <div className="flex gap-2">
          <button
            onClick={clearChat}
            className="p-2 text-gray-400 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
            title="Clear messages"
          >
            <Trash2 className="w-4 h-4" />
          </button>
          <button
            onClick={handleNewSession}
            className="p-2 text-gray-400 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
            title="New session"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4 scrollbar-thin scrollbar-thumb-gray-300">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center px-8">
            <div className="w-16 h-16 rounded-2xl bg-brand/10 border border-brand/20 flex items-center justify-center mb-4">
              <Bot className="w-8 h-8 text-brand" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">
              Lanka Milk Foods AI Assistant
            </h3>
            <p className="text-sm text-gray-500 max-w-md mb-8">
              Ask me about inventory levels, expiry alerts, warehouse status, supplier information,
              or company policies and procedures.
            </p>
            <SuggestedQueries onSelect={(q) => setInput(q)} />
          </div>
        )}

        {messages.map((msg) => (
          msg.isLoading
            ? <TypingIndicator key={msg.id} />
            : <ChatMessageBubble key={msg.id} message={msg} />
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="px-4 pb-4 pt-2 border-t border-surface-border bg-surface-muted">
        <div className="flex items-end gap-3 bg-white rounded-2xl px-4 py-3 border border-gray-200 focus-within:border-brand/50 transition-colors shadow-sm">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask ARIA about inventory, policies, or alerts..."
            rows={1}
            className="flex-1 bg-transparent text-gray-900 placeholder-gray-400 text-sm resize-none outline-none max-h-32 scrollbar-none"
            style={{ overflowY: input.split('\n').length > 3 ? 'auto' : 'hidden' }}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isLoading}
            className={`w-9 h-9 rounded-xl flex items-center justify-center transition-all ${
              input.trim() && !isLoading
                ? 'bg-brand hover:bg-brand-600 text-white shadow-md'
                : 'bg-gray-100 text-gray-400 cursor-not-allowed'
            }`}
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-xs text-gray-400 text-center mt-2">
          ARIA answers only from live inventory data and verified company documents
        </p>
      </div>
    </div>
  );
}
