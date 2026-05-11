import React, { useState } from 'react';
import { Bot, User, Database, FileText, Layers, ChevronDown, ChevronUp, Clock } from 'lucide-react';
import { format } from 'date-fns';
import type { ChatMessage } from '../../types';
import clsx from 'clsx';

interface Props {
  message: ChatMessage;
}

const SOURCE_ICONS = {
  database: { icon: Database, label: 'Live Inventory DB', color: 'text-blue-400 bg-blue-500/10' },
  vector: { icon: FileText, label: 'Knowledge Base', color: 'text-purple-400 bg-purple-500/10' },
  hybrid: { icon: Layers, label: 'DB + Knowledge Base', color: 'text-amber-400 bg-amber-500/10' },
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
        <div className="w-8 h-8 rounded-xl bg-emerald-500/20 flex items-center justify-center flex-shrink-0 mt-1">
          <Bot className="w-4 h-4 text-emerald-400" />
        </div>
      )}

      <div className={clsx('max-w-[75%] space-y-2', isAssistant ? '' : 'items-end flex flex-col')}>
        {/* Message bubble */}
        <div
          className={clsx(
            'px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap',
            isAssistant
              ? 'bg-gray-800 text-gray-100 rounded-tl-md'
              : 'bg-emerald-600 text-white rounded-tr-md',
          )}
        >
          {message.content}
        </div>

        {/* Metadata row */}
        {isAssistant && (message.retrievalSource || message.processingTimeMs) && (
          <div className="flex items-center gap-3 px-1">
            {sourceInfo && (
              <span className={clsx('flex items-center gap-1 text-xs px-2 py-0.5 rounded-full', sourceInfo.color)}>
                <sourceInfo.icon className="w-3 h-3" />
                {sourceInfo.label}
              </span>
            )}
            {message.processingTimeMs && (
              <span className="flex items-center gap-1 text-xs text-gray-500">
                <Clock className="w-3 h-3" />
                {message.processingTimeMs}ms
              </span>
            )}
            <span className="text-xs text-gray-600">
              {format(message.timestamp, 'HH:mm')}
            </span>
          </div>
        )}

        {/* Source documents toggle */}
        {isAssistant && message.sources && message.sources.length > 0 && (
          <div className="px-1">
            <button
              onClick={() => setShowSources((v) => !v)}
              className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-300 transition-colors"
            >
              {showSources ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              {message.sources.length} source{message.sources.length > 1 ? 's' : ''} referenced
            </button>

            {showSources && (
              <div className="mt-2 space-y-2">
                {message.sources.map((src, i) => (
                  <div key={i} className="bg-gray-800/50 rounded-lg p-3 border border-gray-700/50">
                    <p className="text-xs text-purple-400 font-medium mb-1">{src.source}</p>
                    <p className="text-xs text-gray-400 line-clamp-3">{src.content}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {!isAssistant && (
        <div className="w-8 h-8 rounded-xl bg-gray-700 flex items-center justify-center flex-shrink-0 mt-1">
          <User className="w-4 h-4 text-gray-300" />
        </div>
      )}
    </div>
  );
}
