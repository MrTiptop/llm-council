import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import Stage1 from './Stage1';
import Stage2 from './Stage2';
import Stage3 from './Stage3';
import GenrePicker from './GenrePicker';
import './ChatInterface.css';

export default function ChatInterface({
  conversation,
  onSendMessage,
  onNewConversation,
  isLoading,
  error,
  modelSelection,
  onModelSelectionChange,
}) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [conversation, isLoading, error]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [input]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !isLoading) {
      onSendMessage(input, {
        councilModels: modelSelection?.council_models,
        chairmanModel: modelSelection?.chairman_model,
        genre: modelSelection?.genre,
      });
      setInput('');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  if (!conversation) {
    return (
      <div className="chat-interface">
        <div className="welcome-panel">
          <div className="welcome-copy">
            <p className="welcome-kicker">Multi-model deliberation</p>
            <h2 className="welcome-brand">LLM Council</h2>
            <p className="welcome-lede">
              Pose one question. Search a domain like law or video to auto-pick
              focused models, then the council deliberates and a chairman
              synthesizes the answer.
            </p>
            <button type="button" className="primary-btn" onClick={onNewConversation}>
              Start a session
            </button>
          </div>
          <ol className="welcome-steps" aria-label="How it works">
            <li>
              <span>01</span>
              <div>
                <strong>Focus</strong>
                <p>Search a genre to auto-select specialist models</p>
              </div>
            </li>
            <li>
              <span>02</span>
              <div>
                <strong>Deliberate</strong>
                <p>Opinions, anonymized peer review, rankings</p>
              </div>
            </li>
            <li>
              <span>03</span>
              <div>
                <strong>Synthesize</strong>
                <p>Chairman delivers the collective answer</p>
              </div>
            </li>
          </ol>
        </div>
      </div>
    );
  }

  const canSend = conversation.messages.length === 0 && !isLoading;
  const title =
    conversation.title && conversation.title !== 'New Conversation'
      ? conversation.title
      : null;

  return (
    <div className="chat-interface">
      <header className="chat-header">
        <div>
          <p className="chat-kicker">Session</p>
          <h2 className="chat-title">{title || 'New conversation'}</h2>
        </div>
        <p className="chat-mode">
          {modelSelection?.genre
            ? `Focus · ${modelSelection.genre}`
            : 'Single turn'}
        </p>
      </header>

      <div className="messages-container">
        {conversation.messages.length === 0 ? (
          <div className="compose-prompt">
            <h3>What should the council consider?</h3>
            <p>
              Optionally search a domain first (law, video, code…). Matching
              models are selected automatically — then ask your question.
            </p>
            <GenrePicker
              selection={modelSelection}
              onSelectionChange={onModelSelectionChange}
              disabled={isLoading}
            />
          </div>
        ) : (
          conversation.messages.map((msg, index) => (
            <div key={index} className="message-group">
              {msg.role === 'user' ? (
                <div className="user-message">
                  <div className="message-label">Your question</div>
                  <div className="message-content markdown-content">
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  </div>
                </div>
              ) : (
                <div className="assistant-message">
                  <div className="message-label">Council process</div>

                  {(msg.metadata?.genre || msg.metadata?.council_models) && (
                    <div className="roster-note">
                      {msg.metadata.genre && (
                        <span>Focus: {msg.metadata.genre}</span>
                      )}
                      {msg.metadata.council_models && (
                        <span>
                          Council:{' '}
                          {msg.metadata.council_models
                            .map((m) => m.split('/')[1] || m)
                            .join(', ')}
                        </span>
                      )}
                    </div>
                  )}

                  <div className="stage-rail" aria-hidden="true">
                    <span className={msg.stage1 || msg.loading?.stage1 ? 'lit' : ''}>1</span>
                    <span className={msg.stage2 || msg.loading?.stage2 ? 'lit' : ''}>2</span>
                    <span className={msg.stage3 || msg.loading?.stage3 ? 'lit' : ''}>3</span>
                  </div>

                  {msg.loading?.stage1 && (
                    <div className="stage-loading">
                      <div className="spinner" />
                      <span>Stage 1 — collecting individual responses</span>
                    </div>
                  )}
                  {msg.stage1 && <Stage1 responses={msg.stage1} />}

                  {msg.loading?.stage2 && (
                    <div className="stage-loading">
                      <div className="spinner" />
                      <span>Stage 2 — peer rankings</span>
                    </div>
                  )}
                  {msg.stage2 && (
                    <Stage2
                      rankings={msg.stage2}
                      labelToModel={msg.metadata?.label_to_model}
                      aggregateRankings={msg.metadata?.aggregate_rankings}
                    />
                  )}

                  {msg.loading?.stage3 && (
                    <div className="stage-loading">
                      <div className="spinner" />
                      <span>Stage 3 — final synthesis</span>
                    </div>
                  )}
                  {msg.stage3 && <Stage3 finalResponse={msg.stage3} />}
                </div>
              )}
            </div>
          ))
        )}

        {error && (
          <div className="error-banner" role="alert">
            {error}
          </div>
        )}

        {isLoading && (
          <div className="loading-indicator">
            <div className="spinner" />
            <span>Consulting the council…</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {canSend ? (
        <form className="composer" onSubmit={handleSubmit}>
          <label className="composer-label" htmlFor="council-question">
            Question
          </label>
          <div className="composer-row">
            <textarea
              id="council-question"
              ref={textareaRef}
              className="message-input"
              placeholder="Ask clearly. Enter to send, Shift+Enter for a new line."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={isLoading}
              rows={2}
            />
            <button
              type="submit"
              className="primary-btn send-button"
              disabled={!input.trim() || isLoading}
            >
              Consult
            </button>
          </div>
        </form>
      ) : conversation.messages.length > 0 ? (
        <div className="composer complete-bar">
          <p>This session is complete. Start another to ask a new question.</p>
          <button type="button" className="primary-btn" onClick={onNewConversation}>
            New conversation
          </button>
        </div>
      ) : null}
    </div>
  );
}
