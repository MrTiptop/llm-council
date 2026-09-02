import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import './Stage1.css';
import './Stage2.css';

function shortName(model) {
  return model?.split('/')[1] || model;
}

function deAnonymizeText(text, labelToModel) {
  if (!labelToModel) return text;

  let result = text;
  Object.entries(labelToModel).forEach(([label, model]) => {
    const modelShortName = shortName(model);
    result = result.replace(new RegExp(label, 'g'), `**${modelShortName}**`);
  });
  return result;
}

export default function Stage2({ rankings, labelToModel, aggregateRankings }) {
  const [activeTab, setActiveTab] = useState(0);

  if (!rankings || rankings.length === 0) {
    return null;
  }

  return (
    <section className="stage stage2">
      <header className="stage-header">
        <span className="stage-index">02</span>
        <div>
          <h3 className="stage-title">Peer rankings</h3>
          <p className="stage-sub">
            Models judged anonymized answers. Names below are restored for
            readability only.
          </p>
        </div>
      </header>

      {aggregateRankings && aggregateRankings.length > 0 && (
        <div className="aggregate-rankings">
          <h4>Aggregate standing</h4>
          <ol className="aggregate-list">
            {aggregateRankings.map((agg, index) => (
              <li key={agg.model || index} className="aggregate-item">
                <span className="rank-position">{index + 1}</span>
                <span className="rank-model">{shortName(agg.model)}</span>
                <span className="rank-meta">
                  avg {agg.average_rank.toFixed(2)} · {agg.rankings_count} votes
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}

      <h4 className="evals-heading">Raw evaluations</h4>
      <div className="tabs" role="tablist" aria-label="Peer evaluations">
        {rankings.map((rank, index) => (
          <button
            key={rank.model || index}
            type="button"
            role="tab"
            aria-selected={activeTab === index}
            className={`tab ${activeTab === index ? 'active' : ''}`}
            onClick={() => setActiveTab(index)}
          >
            {shortName(rank.model)}
          </button>
        ))}
      </div>

      <div className="tab-panel" role="tabpanel">
        <div className="ranking-model">{rankings[activeTab].model}</div>
        <div className="ranking-content markdown-content">
          <ReactMarkdown>
            {deAnonymizeText(rankings[activeTab].ranking, labelToModel)}
          </ReactMarkdown>
        </div>

        {rankings[activeTab].parsed_ranking?.length > 0 && (
          <div className="parsed-ranking">
            <strong>Extracted ranking</strong>
            <ol>
              {rankings[activeTab].parsed_ranking.map((label, i) => (
                <li key={`${label}-${i}`}>
                  {labelToModel?.[label]
                    ? shortName(labelToModel[label])
                    : label}
                </li>
              ))}
            </ol>
          </div>
        )}
      </div>
    </section>
  );
}
