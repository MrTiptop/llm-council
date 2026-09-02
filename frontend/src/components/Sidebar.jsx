import './Sidebar.css';

function shortModelName(modelId) {
  if (!modelId) return '';
  const parts = modelId.split('/');
  return parts[1] || modelId;
}

export default function Sidebar({
  conversations,
  currentConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  config,
  isOpen,
}) {
  return (
    <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
      <div className="sidebar-header">
        <div className="brand-block">
          <p className="brand-kicker">Deliberation</p>
          <h1 className="brand-title">LLM Council</h1>
        </div>
        <button type="button" className="new-conversation-btn" onClick={onNewConversation}>
          New conversation
        </button>
      </div>

      {config && (
        <div className="council-config">
          <div className="config-status">
            <span
              className={`status-dot ${config.api_key_configured ? 'ok' : 'missing'}`}
              aria-hidden="true"
            />
            <span className="config-label">
              {config.api_key_configured ? 'OpenRouter ready' : 'API key missing'}
            </span>
          </div>
          <ul className="config-models" aria-label="Council models">
            {config.council_models?.map((model) => (
              <li key={model}>{shortModelName(model)}</li>
            ))}
          </ul>
          <p className="config-chairman">
            Chair <span>{shortModelName(config.chairman_model)}</span>
          </p>
        </div>
      )}

      <div className="conversation-section">
        <h2 className="section-label">Sessions</h2>
        <div className="conversation-list">
          {conversations.length === 0 ? (
            <div className="no-conversations">No sessions yet</div>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                className={`conversation-item ${
                  conv.id === currentConversationId ? 'active' : ''
                }`}
                onClick={() => onSelectConversation(conv.id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectConversation(conv.id);
                  }
                }}
              >
                <div className="conversation-main">
                  <div className="conversation-title">
                    {conv.title || 'New conversation'}
                  </div>
                  <div className="conversation-meta">
                    {conv.message_count === 0
                      ? 'Empty'
                      : `${conv.message_count} message${conv.message_count === 1 ? '' : 's'}`}
                  </div>
                </div>
                <button
                  type="button"
                  className="delete-conversation-btn"
                  title="Delete conversation"
                  aria-label="Delete conversation"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteConversation(conv.id);
                  }}
                >
                  ×
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </aside>
  );
}
