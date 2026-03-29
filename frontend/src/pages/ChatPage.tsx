import { useState, useRef, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import { chatApi } from '../api/client';
import type { ChatMessage } from '../types';

export function ChatPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || !projectId || loading) return;
    const query = input.trim();
    setInput('');
    setMessages((m) => [...m, { role: 'user', content: query }]);
    setLoading(true);

    try {
      const res = await chatApi.send(projectId, query);
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          content: res.data.answer,
          relevant_nodes: res.data.relevant_nodes,
          relevant_edges: res.data.relevant_edges,
        },
      ]);
    } catch (e: any) {
      setMessages((m) => [
        ...m,
        { role: 'assistant', content: `Error: ${e.response?.data?.detail || e.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="glass-strong px-6 py-3 border-b border-[hsla(var(--border)/0.5)]">
        <h2 className="text-sm font-semibold">Chat with Codebase</h2>
        <p className="text-xs text-[hsl(var(--text-secondary))]">Ask questions about the project's architecture and code</p>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-[hsl(var(--text-secondary))] mt-20">
            <p className="text-lg mb-2">💬</p>
            <p className="text-sm">Ask anything about the codebase.</p>
            <p className="text-xs mt-1 opacity-60">e.g., "How does authentication work?" or "What calls the database?"</p>
          </div>
        )}

        {messages.map((msg, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[75%] rounded-xl px-4 py-3 text-sm ${
                msg.role === 'user'
                  ? 'bg-[hsl(var(--accent))] text-white'
                  : 'glass'
              }`}
            >
              {msg.role === 'assistant' ? (
                <div className="prose prose-sm prose-invert max-w-none">
                  <ReactMarkdown>{msg.content}</ReactMarkdown>
                </div>
              ) : (
                msg.content
              )}
            </div>
          </motion.div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="glass rounded-xl px-4 py-3">
              <div className="flex gap-1">
                <span className="w-2 h-2 rounded-full bg-[hsl(var(--accent))] animate-bounce" style={{ animationDelay: '0ms' }} />
                <span className="w-2 h-2 rounded-full bg-[hsl(var(--accent))] animate-bounce" style={{ animationDelay: '150ms' }} />
                <span className="w-2 h-2 rounded-full bg-[hsl(var(--accent))] animate-bounce" style={{ animationDelay: '300ms' }} />
              </div>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="glass-strong px-6 py-4 border-t border-[hsla(var(--border)/0.5)]">
        <div className="flex gap-3 max-w-3xl mx-auto">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
            placeholder="Ask about the codebase..."
            className="flex-1 bg-[hsla(var(--bg-glass)/0.5)] border border-[hsla(var(--border)/0.5)] rounded-lg px-4 py-2 text-sm outline-none focus:border-[hsl(var(--accent))] transition-colors"
            disabled={loading}
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="px-4 py-2 rounded-lg bg-[hsl(var(--accent))] text-white text-sm font-medium hover:opacity-90 transition-opacity disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}
