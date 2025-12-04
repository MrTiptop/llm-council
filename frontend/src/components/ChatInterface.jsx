import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import Stage1 from './Stage1';
import Stage2 from './Stage2';
import Stage3 from './Stage3';
import { api } from '../api';
import './ChatInterface.css';

export default function ChatInterface({
  conversation,
  onSendMessage,
  isLoading,
  chairmanModel,
  onConversationUpdate,
}) {
  const [input, setInput] = useState('');
  const [editingIndex, setEditingIndex] = useState(null);
  const [editContent, setEditContent] = useState('');
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [conversation]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !isLoading) {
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

  const handleEdit = (index, currentContent) => {
    setEditingIndex(index);
    setEditContent(currentContent);
  };

  const handleCancelEdit = () => {
    setEditingIndex(null);
    setEditContent('');
  };

  const handleSaveEdit = async (index) => {
    if (!editContent.trim()) {
      return;
    }

    try {
      const updatedConversation = await api.updateMessage(
        conversation.id,
        index,
        editContent.trim()
      );
      
      if (onConversationUpdate) {
        onConversationUpdate(updatedConversation);
      }
      
      setEditingIndex(null);
      setEditContent('');
      
      // Automatically trigger a new response after editing
      // The edited message is the last user message, so we can resend it
      if (onSendMessage) {
        onSendMessage(editContent.trim());
      }
    } catch (error) {
      console.error('Failed to update message:', error);
      const errorMessage = error.message || 'Failed to update message. Please try again.';
      alert(`Error: ${errorMessage}`);
    }
  };

  const handleEditKeyDown = (e, index) => {
    // Save on Ctrl/Cmd + Enter
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      handleSaveEdit(index);
    }
    // Cancel on Escape
    if (e.key === 'Escape') {
      e.preventDefault();
      handleCancelEdit();
    }
  };

  if (!conversation) {
    return (
      <div className="chat-interface">
        <div className="empty-state">
          <img src="/logo.png" alt="D3LT4 AI Logo" className="empty-state-logo" />
          <h2>Welcome to D3LT4 AI Council</h2>
          <p>Create a new conversation to get started</p>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-interface">
      <div className="messages-container">
        {conversation.messages.length === 0 ? (
          <div className="empty-state">
            <h2>Start a conversation</h2>
            <p>Ask a question to consult the D3LT4 AI Council</p>
          </div>
        ) : (
          conversation.messages.map((msg, index) => {
            // Generate stable key: use message role + index + content hash for user messages
            // or stage1 data for assistant messages
            const messageKey = msg.role === 'user' 
              ? `user-${index}-${msg.content?.substring(0, 20).replace(/\s/g, '')}` 
              : `assistant-${index}-${msg.stage1 ? 'has-stage1' : 'pending'}`;
            
            return (
            <div key={messageKey} className="message-group">
              {msg.role === 'user' ? (
                <div className="user-message">
                  <div className="message-header">
                    <div className="message-label">You</div>
                    {editingIndex !== index && (
                      <button
                        className="edit-button"
                        onClick={() => handleEdit(index, msg.content)}
                        title="Edit message (Ctrl/Cmd + Enter to save, Esc to cancel)"
                      >
                        ✏️
                      </button>
                    )}
                  </div>
                  {editingIndex === index ? (
                    <div className="edit-mode">
                      <textarea
                        className="edit-textarea"
                        value={editContent}
                        onChange={(e) => setEditContent(e.target.value)}
                        onKeyDown={(e) => handleEditKeyDown(e, index)}
                        rows={4}
                        autoFocus
                      />
                      <div className="edit-actions">
                        <button
                          className="save-button"
                          onClick={() => handleSaveEdit(index)}
                          disabled={!editContent.trim()}
                        >
                          Save
                        </button>
                        <button
                          className="cancel-button"
                          onClick={handleCancelEdit}
                        >
                          Cancel
                        </button>
                        <span className="edit-hint">Ctrl/Cmd+Enter to save, Esc to cancel</span>
                      </div>
                    </div>
                  ) : (
                    <div className="message-content">
                      <div className="markdown-content">
                        <ReactMarkdown>{msg.content}</ReactMarkdown>
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="assistant-message">
                  <div className="message-label">LLM Council</div>

                  {/* Stage 1 */}
                  {msg.loading?.stage1 && (
                    <div className="stage-loading">
                      <div className="spinner"></div>
                      <span>Running Stage 1: Collecting individual responses...</span>
                    </div>
                  )}
                  {msg.stage1 && <Stage1 responses={msg.stage1} />}

                  {/* Stage 2 */}
                  {msg.loading?.stage2 && (
                    <div className="stage-loading">
                      <div className="spinner"></div>
                      <span>Running Stage 2: Peer rankings...</span>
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
                      <span>Running Stage 3: Final synthesis...</span>
                    </div>
                  )}
                  {msg.stage3 && <Stage3 finalResponse={msg.stage3} />}
                </div>
              )}
            </div>
            );
          })
        )}

        {isLoading && (
          <div className="loading-indicator">
            <div className="spinner"></div>
            <span>Consulting the council...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form className="input-form" onSubmit={handleSubmit}>
        <textarea
          className="message-input"
          placeholder="Ask your question... (Shift+Enter for new line, Enter to send)"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isLoading}
          rows={3}
        />
        <button
          type="submit"
          className="send-button"
          disabled={!input.trim() || isLoading}
        >
          Send
        </button>
      </form>
    </div>
  );
}
