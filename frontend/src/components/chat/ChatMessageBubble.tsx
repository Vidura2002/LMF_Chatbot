import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Bot, User, Database, FileText, Layers, ChevronDown, ChevronUp, Clock } from 'lucide-react';
import { format } from 'date-fns';
import type { ChatMessage } from '../../types';
import clsx from 'clsx';

interface Props {
  message: ChatMessage;
}

const SOURCE_ICONS = {
  database: { icon: Database, label: 'Live Inventory DB', color: 'text-blue-600 bg-blue-50' },
  vector: { icon: FileText, label: 'Knowledge Base', color: 'text-purple-600 bg-purple-50' },
  hybrid: { icon: Layers, label: 'DB + Knowledge Base', color: 'text-amber-600 bg-amber-50' },
  none: null,
};

export function ChatMessageBubble({ message }: Props) {
  const [showSources, setShowSources] = useState(false);
  const isAssistant = message.role === 'assistant';
  const sourceInfo = message.retrievalSource
    ? SOURCE_ICONS[message.retrievalSource as keyof typeof SOURCE_ICONS]
    : null;

  return (
    <div className={clsx('flex gap-3', isAssistant ? 'justify-start' : 'justify-end')}>
      {isAssistant && (
        <div className="w-8 h-8 rounded-xl bg-brand flex items-center justify-center flex-shrink-0 mt-1">
          <Bot className="w-4 h-4 text-white" />
        </div>
      )}

      <div className={clsx('max-w-[75%] space-y-2', isAssistant ? '' : 'items-end flex flex-col')}>
        {/* Message bubble */}
        <div
          className={clsx(
            'px-4 py-3 rounded-2xl text-sm leading-relaxed',
            isAssistant
              ? 'bg-surface-muted text-gray-800 rounded-tl-md border-l-2 border-brand/30'
              : 'bg-white text-gray-900 rounded-tr-md border border-gray-200 shadow-sm',
          )}
        >
          {isAssistant ? (
            <div className="markdown-content">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  // Tables
                  table: ({ children }) => (
                    <div className="overflow-x-auto my-3 rounded-lg border border-gray-200">
                      <table className="w-full text-xs">{children}</table>
                    </div>
                  ),
                  thead: ({ children }) => (
                    <thead className="bg-gray-50 text-gray-600">{children}</thead>
                  ),
                  tbody: ({ children }) => (
                    <tbody className="divide-y divide-gray-100">{children}</tbody>
                  ),
                  tr: ({ children }) => (
                    <tr className="hover:bg-gray-50 transition-colors">{children}</tr>
                  ),
                  th: ({ children }) => (
                    <th className="px-3 py-2 text-left font-semibold text-gray-700 whitespace-nowrap">{children}</th>
                  ),
                  td: ({ children }) => (
                    <td className="px-3 py-2 text-gray-600 whitespace-nowrap">{children}</td>
                  ),
                  // Headings
                  h1: ({ children }) => <h1 className="text-base font-bold text-gray-900 mt-3 mb-2">{children}</h1>,
                  h2: ({ children }) => <h2 className="text-sm font-bold text-gray-900 mt-3 mb-1.5">{children}</h2>,
                  h3: ({ children }) => <h3 className="text-sm font-semibold text-brand mt-2 mb-1">{children}</h3>,
                  // Lists
                  ul: ({ children }) => <ul className="list-disc list-inside my-1.5 space-y-0.5">{children}</ul>,
                  ol: ({ children }) => <ol className="list-decimal list-inside my-1.5 space-y-0.5">{children}</ol>,
                  li: ({ children }) => <li className="text-gray-700">{children}</li>,
                  // Inline
                  strong: ({ children }) => <strong className="font-semibold text-gray-900">{children}</strong>,
                  em: ({ children }) => <em className="text-gray-600 italic">{children}</em>,
                  // Paragraphs
                  p: ({ children }) => <p className="my-1.5">{children}</p>,
                  // Code
                  code: ({ children }) => (
                    <code className="bg-gray-100 text-brand px-1 py-0.5 rounded text-xs font-mono">{children}</code>
                  ),
                  // Horizontal rules
                  hr: () => <hr className="border-gray-200 my-3" />,
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>
          ) : (
            <span className="whitespace-pre-wrap">{message.content}</span>
          )}
        </div>

        {/* Metadata row */}
        {isAssistant && (message.retrievalSource || message.processingTimeMs) && (
          <div className="flex items-center gap-3 px-1">
            {sourceInfo && (
              <span className={clsx('flex items-center gap-1 text-xs px-2 py-0.5 rounded-full border', sourceInfo.color)}>
                <sourceInfo.icon className="w-3 h-3" />
                {sourceInfo.label}
              </span>
            )}
            {message.processingTimeMs && (
              <span className="flex items-center gap-1 text-xs text-gray-400">
                <Clock className="w-3 h-3" />
                {message.processingTimeMs}ms
              </span>
            )}
            <span className="text-xs text-gray-400">
              {format(message.timestamp, 'HH:mm')}
            </span>
          </div>
        )}

        {/* Source documents toggle */}
        {isAssistant && message.sources && message.sources.length > 0 && (
          <div className="px-1">
            <button
              onClick={() => setShowSources((v) => !v)}
              className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-700 transition-colors"
            >
              {showSources ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              {message.sources.length} source{message.sources.length > 1 ? 's' : ''} referenced
            </button>

            {showSources && (
              <div className="mt-2 space-y-2">
                {message.sources.map((src, i) => (
                  <div key={i} className="bg-white rounded-lg p-3 border border-gray-200 shadow-sm">
                    <p className="text-xs text-brand font-medium mb-1">{src.source}</p>
                    <p className="text-xs text-gray-500 line-clamp-3">{src.content}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {!isAssistant && (
        <div className="w-8 h-8 rounded-xl bg-gray-200 flex items-center justify-center flex-shrink-0 mt-1">
          <User className="w-4 h-4 text-gray-500" />
        </div>
      )}
    </div>
  );
}
