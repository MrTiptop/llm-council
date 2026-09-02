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
}) {
  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <h1>LLM Council</h1>
        <button className="new-conversation-btn" onClick={onNewConversation}>
          + New Conversation
        </button>
      </div>

      {config && (
        <div className="council-config">
          <div className="config-status">
            <span
              className={`status-dot ${config.api_key_configured ? 'ok' : 'missing'}`}
              title={
                config.api_key_configured
                  ? 'OpenRouter API key configured'
                  : 'OPENROUTER_API_KEY missing'
              }
            />
            <span className="config-label">
              {config.api_key_configured ? 'API ready' : 'API key missing'}
            </span>
          </div>
          <div className="config-models">
            {config.council_models?.map((model) => (
              <span key={model} className="model-chip">
                {shortModelName(model)}
              </span>
            ))}
          </div>
          <div className="config-chairman">
            Chair: {shortModelName(config.chairman_model)}
          </div>
        </div>
      )}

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
              onClick={() => onSelectConversation(conv.id)}
            >
              <div className="conversation-main">
                <div className="conversation-title">
                  {conv.title || 'New Conversation'}
                </div>
                <div className="conversation-meta">
                  {conv.message_count} messages
                </div>
              </div>
              <button
                className="delete-conversation-btn"
                title="Delete conversation"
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
  );
}
