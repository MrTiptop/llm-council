import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import './Stage1.css';

function shortName(model) {
  return model?.split('/')[1] || model;
}

export default function Stage1({ responses }) {
  const [activeTab, setActiveTab] = useState(0);

  if (!responses || responses.length === 0) {
    return null;
  }

  return (
    <section className="stage stage1">
      <header className="stage-header">
        <span className="stage-index">01</span>
        <div>
          <h3 className="stage-title">Individual responses</h3>
          <p className="stage-sub">First opinions from each council member</p>
        </div>
      </header>

      <div className="tabs" role="tablist" aria-label="Model responses">
        {responses.map((resp, index) => (
          <button
            key={resp.model || index}
            type="button"
            role="tab"
            aria-selected={activeTab === index}
            className={`tab ${activeTab === index ? 'active' : ''}`}
            onClick={() => setActiveTab(index)}
          >
            {shortName(resp.model)}
          </button>
        ))}
      </div>

      <div className="tab-panel" role="tabpanel">
        <div className="model-name">{responses[activeTab].model}</div>
        <div className="response-text markdown-content">
          <ReactMarkdown>{responses[activeTab].response}</ReactMarkdown>
        </div>
      </div>
    </section>
  );
}
