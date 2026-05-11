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
    <div className="flex flex-col h-full bg-gray-950">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-gray-800 bg-gray-900">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-emerald-500/20 flex items-center justify-center">
            <Bot className="w-5 h-5 text-emerald-400" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white">ARIA</h2>
            <p className="text-xs text-gray-400">Inventory Intelligence Assistant</p>
          </div>
          <div className="w-2 h-2 rounded-full bg-emerald-500 ml-2 animate-pulse" />
        </div>
        <div className="flex gap-2">
          <button
            onClick={clearChat}
            className="p-2 text-gray-400 hover:text-white hover:bg-gray-800 rounded-lg transition-colors"
            title="Clear messages"
          >
            <Trash2 className="w-4 h-4" />
          </button>
          <button
            onClick={handleNewSession}
            className="p-2 text-gray-400 hover:text-white hover:bg-gray-800 rounded-lg transition-colors"
            title="New session"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4 scrollbar-thin scrollbar-thumb-gray-700">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center px-8">
            <div className="w-16 h-16 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center mb-4">
              <Bot className="w-8 h-8 text-emerald-400" />
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">
              Lanka Milk Foods AI Assistant
            </h3>
            <p className="text-sm text-gray-400 max-w-md mb-8">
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
      <div className="px-4 pb-4 pt-2 border-t border-gray-800 bg-gray-900">
        <div className="flex items-end gap-3 bg-gray-800 rounded-2xl px-4 py-3 border border-gray-700 focus-within:border-emerald-500/50 transition-colors">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about inventory, stock levels, expiry dates, policies..."
            rows={1}
            className="flex-1 bg-transparent text-white placeholder-gray-500 text-sm resize-none outline-none max-h-32 scrollbar-none"
            style={{ overflowY: input.split('\n').length > 3 ? 'auto' : 'hidden' }}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isLoading}
            className={`w-8 h-8 rounded-xl flex items-center justify-center transition-all ${
              input.trim() && !isLoading
                ? 'bg-emerald-500 hover:bg-emerald-400 text-white'
                : 'bg-gray-700 text-gray-500 cursor-not-allowed'
            }`}
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-xs text-gray-600 text-center mt-2">
          ARIA answers only from live inventory data and verified company documents
        </p>
      </div>
    </div>
  );
}
