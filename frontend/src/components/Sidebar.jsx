import { useState, useEffect } from 'react';
import './Sidebar.css';

export default function Sidebar({
  conversations,
  currentConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  chairmanModel,
  availableModels,
  onChairmanChange,
  onOpenSettings,
}) {
  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <div className="logo-container">
          <img src="/logo.png" alt="D3LT4 AI Logo" className="logo-icon" />
        </div>
        
        <div className="header-controls">
          <button className="new-conversation-btn" onClick={onNewConversation}>
            + New Conversation
          </button>
          
          {onOpenSettings && (
            <button className="settings-btn" onClick={onOpenSettings} title="Settings">
              ⚙️ Settings
            </button>
          )}
          
          {availableModels.length > 0 && (
            <div className="chairman-selector">
              <label htmlFor="chairman-select" className="chairman-label">
                CHAIRMAN:
              </label>
              <select
                id="chairman-select"
                className="chairman-select"
                value={chairmanModel || ''}
                onChange={(e) => onChairmanChange(e.target.value)}
              >
                {availableModels.map((model) => (
                  <option key={model} value={model}>
                    {model.split('/')[1] || model}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      <div className="conversation-list">
        {conversations.length === 0 ? (
          <div className="no-conversations">No conversations yet</div>
        ) : (
          conversations.map((conv) => (
            <div
              key={conv.id}
              className={`conversation-item ${
                conv.id === currentConversationId ? 'active' : ''
              }`}
            >
              <div
                className="conversation-content"
                onClick={() => onSelectConversation(conv.id)}
              >
                <div className="conversation-title">
                  {conv.title || 'New Conversation'}
                </div>
                <div className="conversation-meta">
                  {conv.message_count} messages
                </div>
              </div>
              <button
                className="delete-conversation-btn"
                onClick={(e) => {
                  e.stopPropagation();
                  if (window.confirm('Are you sure you want to delete this conversation?')) {
                    onDeleteConversation(conv.id);
                  }
                }}
                aria-label="Delete conversation"
              >
                ×
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
