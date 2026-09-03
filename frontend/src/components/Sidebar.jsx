// MrTiptop
import './Sidebar.css';

function ConversationRow({
  conv,
  isActive,
  onSelect,
  onArchive,
  onDelete,
}) {
  return (
    <div className={`conversation-row ${isActive ? 'active' : ''}`}>
      <button
        type="button"
        className="conversation-main"
        onClick={() => onSelect(conv.id)}
      >
        <div className="conversation-title">
          {conv.title || 'New deliberation'}
        </div>
        <div className="conversation-meta">
          {conv.message_count}{' '}
          {conv.message_count === 1 ? 'message' : 'messages'}
          {conv.topic_query ? ` · ${conv.topic_query}` : ''}
        </div>
      </button>

      <div className="conversation-actions">
        <button
          type="button"
          className="row-action archive"
          title="Archive"
          aria-label={`Archive ${conv.title || 'conversation'}`}
          onClick={() => onArchive(conv.id)}
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <path d="M21 8v13H3V8M1 3h22v5H1zM10 12h4" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
        <button
          type="button"
          className="row-action delete"
          title="Delete"
          aria-label={`Delete ${conv.title || 'conversation'}`}
          onClick={() => onDelete(conv.id)}
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </div>
    </div>
  );
}

export default function Sidebar({
  conversations,
  currentConversationId,
  onSelectConversation,
  onNewConversation,
  onArchiveConversation,
  onDeleteConversation,
  theme,
  onToggleTheme,
}) {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <span className="brand-mark-halo" />
            <span className="brand-mark-ring" />
            <span className="brand-mark-core">
              <span className="brand-dot" />
              <span className="brand-dot" />
              <span className="brand-dot brand-dot-lead" />
            </span>
            <span className="brand-mark-flare" />
          </div>
          <div className="brand-text">
            <h1 className="brand-name">Quorum</h1>
            <p className="brand-tagline">LLM Council</p>
          </div>
        </div>
        <button className="new-conversation-btn" onClick={onNewConversation}>
          New deliberation
        </button>
      </div>

      <div className="conversation-list">
        {conversations.length === 0 ? (
          <div className="no-conversations">No sessions yet</div>
        ) : (
          conversations.map((conv) => (
            <ConversationRow
              key={conv.id}
              conv={conv}
              isActive={conv.id === currentConversationId}
              onSelect={onSelectConversation}
              onArchive={onArchiveConversation}
              onDelete={onDeleteConversation}
            />
          ))
        )}
      </div>

      <div className="sidebar-footer">
        <button
          type="button"
          className="theme-toggle"
          onClick={onToggleTheme}
          aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
        >
          <span className="theme-toggle-icon" aria-hidden="true">
            {theme === 'light' ? (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
              </svg>
            ) : (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="4" />
                <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" />
              </svg>
            )}
          </span>
          <span>{theme === 'light' ? 'Dark mode' : 'Light mode'}</span>
        </button>
      </div>
    </aside>
  );
}
