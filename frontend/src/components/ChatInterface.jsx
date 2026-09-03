import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import Stage1 from './Stage1';
import Stage2 from './Stage2';
import Stage3 from './Stage3';
import ModelSearch from './ModelSearch';
import './ChatInterface.css';

export default function ChatInterface({
  conversation,
  onSendMessage,
  isLoading,
  selectedModels,
  onModelsChange,
  topicQuery,
  onTopicChange,
  onSaveModels,
}) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [conversation]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (input.trim() && !isLoading) {
      if (onSaveModels) {
        await onSaveModels();
      }
      onSendMessage(input);
      setInput('');
    }
  };

  const handleKeyDown = (e) => {
    // Submit on Enter (without Shift)
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const modelLabel = (conversation?.models || selectedModels || [])
    .map((id) => id.split('/')[1] || id)
    .slice(0, 4)
    .join(', ');

  if (!conversation) {
    return (
      <div className="chat-interface">
        <div className="empty-state welcome-hero">
          <div className="hero-orb" aria-hidden="true">
            <span className="hero-orb-core" />
            <span className="hero-orb-ring hero-orb-ring-a" />
            <span className="hero-orb-ring hero-orb-ring-b" />
            <span className="hero-orb-ring hero-orb-ring-c" />
            <span className="hero-orb-scan" />
            <span className="hero-orb-flare" />
          </div>
          <p className="hero-eyebrow">Multi-model deliberation</p>
          <h2 className="hero-title">Quorum</h2>
          <p className="hero-copy">
            Ask once. Multiple models answer, rank each other in secret, then a
            chairman delivers the final verdict.
          </p>
          <p className="hero-hint">Start a new deliberation from the sidebar.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-interface">
      <div className="messages-container">
        {conversation.messages.length === 0 ? (
          <div className="empty-state session-ready">
            <div className="hero-orb hero-orb-sm" aria-hidden="true">
              <span className="hero-orb-core" />
              <span className="hero-orb-ring hero-orb-ring-a" />
              <span className="hero-orb-ring hero-orb-ring-b" />
              <span className="hero-orb-ring hero-orb-ring-c" />
              <span className="hero-orb-scan" />
              <span className="hero-orb-flare" />
            </div>
            <h2 className="hero-title hero-title-sm">Open the floor</h2>
            <p className="hero-copy">
              Search for specialist models, then pose your question. Quorum will
              convene only your selected council.
            </p>
            <div className="session-model-picker">
              <ModelSearch
                selectedModels={selectedModels}
                onChange={onModelsChange}
                topicQuery={topicQuery}
                onTopicChange={onTopicChange}
              />
            </div>
          </div>
        ) : (
          conversation.messages.map((msg, index) => (
            <div key={index} className="message-group">
              {msg.role === 'user' ? (
                <div className="user-message">
                  <div className="message-label">You</div>
                  <div className="message-content">
                    <div className="markdown-content">
                      <ReactMarkdown>{msg.content}</ReactMarkdown>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="assistant-message">
                  <div className="message-label">
                    Quorum
                    {modelLabel && (
                      <span className="council-lineup"> · {modelLabel}</span>
                    )}
                  </div>

                  {/* Stage 1 */}
                  {msg.loading?.stage1 && (
                    <div className="stage-loading">
                      <div className="spinner"></div>
                      <span>Stage 1 — Collecting individual responses…</span>
                    </div>
                  )}
                  {msg.stage1 && <Stage1 responses={msg.stage1} />}

                  {/* Stage 2 */}
                  {msg.loading?.stage2 && (
                    <div className="stage-loading">
                      <div className="spinner"></div>
                      <span>Stage 2 — Peer rankings in progress…</span>
                    </div>
                  )}
                  {msg.stage2 && (
                    <Stage2
                      rankings={msg.stage2}
                      labelToModel={msg.metadata?.label_to_model}
                      aggregateRankings={msg.metadata?.aggregate_rankings}
                    />
                  )}

                  {/* Stage 3 */}
                  {msg.loading?.stage3 && (
                    <div className="stage-loading">
                      <div className="spinner"></div>
                      <span>Stage 3 — Chairman synthesizing the verdict…</span>
                    </div>
                  )}
                  {msg.stage3 && <Stage3 finalResponse={msg.stage3} />}
                </div>
              )}
            </div>
          ))
        )}

        {isLoading && (
          <div className="loading-indicator">
            <div className="spinner"></div>
            <span>Convening Quorum…</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form className="input-form" onSubmit={handleSubmit}>
        <textarea
          className="message-input"
          placeholder="Ask Quorum anything… (Shift+Enter for new line, Enter to send)"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isLoading || selectedModels.length === 0}
          rows={3}
        />
        <button
          type="submit"
          className="send-button"
          disabled={!input.trim() || isLoading || selectedModels.length === 0}
          aria-label="Send"
        >
          <svg
            className="send-button-icon"
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M12 19V5M12 5l-6 6M12 5l6 6"
              stroke="currentColor"
              strokeWidth="2.4"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      </form>
    </div>
  );
}
