import { useEffect, useState } from 'react';
import { api } from '../api';
import './ModelSearch.css';

const MAX_MODELS = 6;

export default function ModelSearch({
  selectedModels,
  onChange,
  topicQuery,
  onTopicChange,
  compact = false,
}) {
  const [query, setQuery] = useState(topicQuery || '');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [defaults, setDefaults] = useState([]);

  useEffect(() => {
    setQuery(topicQuery || '');
  }, [topicQuery]);

  useEffect(() => {
    const handle = setTimeout(async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await api.searchModels(query, { limit: 20 });
        setResults(data.models || []);
        if (data.defaults) setDefaults(data.defaults);
      } catch (err) {
        console.error(err);
        setError('Could not search models. Is the backend running?');
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 280);

    return () => clearTimeout(handle);
  }, [query]);

  const toggleModel = (modelId) => {
    if (selectedModels.includes(modelId)) {
      onChange(selectedModels.filter((id) => id !== modelId));
      return;
    }
    if (selectedModels.length >= MAX_MODELS) return;
    onChange([...selectedModels, modelId]);
  };

  const useDefaults = () => {
    onChange(defaults.length ? defaults : selectedModels);
    onTopicChange?.('');
    setQuery('');
  };

  const selectTopMatches = () => {
    const top = results.slice(0, Math.min(4, results.length)).map((m) => m.id);
    if (top.length) {
      onChange(top);
      onTopicChange?.(query.trim());
    }
  };

  return (
    <div className={`model-search ${compact ? 'model-search-compact' : ''}`}>
      <div className="model-search-header">
        <label className="model-search-label" htmlFor="model-topic-search">
          Find expert models
        </label>
        <p className="model-search-hint">
          Search a topic (e.g. video, coding, medical). Quorum will convene only
          the models you select.
        </p>
      </div>

      <div className="model-search-bar">
        <input
          id="model-topic-search"
          type="search"
          className="model-search-input"
          placeholder="Search models by topic…"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            onTopicChange?.(e.target.value);
          }}
        />
        {loading && <span className="model-search-status">Searching…</span>}
      </div>

      <div className="model-search-actions">
        <button type="button" className="model-search-chip-btn" onClick={selectTopMatches} disabled={!results.length}>
          Use top matches
        </button>
        <button type="button" className="model-search-chip-btn ghost" onClick={useDefaults}>
          Reset defaults
        </button>
        <span className="model-search-count">
          {selectedModels.length}/{MAX_MODELS} selected
        </span>
      </div>

      {selectedModels.length > 0 && (
        <div className="selected-models">
          {selectedModels.map((id) => (
            <button
              key={id}
              type="button"
              className="selected-model-pill"
              onClick={() => toggleModel(id)}
              title="Remove from council"
            >
              {id.split('/')[1] || id}
              <span aria-hidden="true">×</span>
            </button>
          ))}
        </div>
      )}

      {error && <div className="model-search-error">{error}</div>}

      <div className="model-results">
        {results.map((model) => {
          const selected = selectedModels.includes(model.id);
          const disabled = !selected && selectedModels.length >= MAX_MODELS;
          return (
            <button
              key={model.id}
              type="button"
              className={`model-result ${selected ? 'selected' : ''}`}
              onClick={() => toggleModel(model.id)}
              disabled={disabled}
            >
              <div className="model-result-top">
                <span className="model-result-name">{model.name}</span>
                {selected && <span className="model-result-check">On council</span>}
              </div>
              <div className="model-result-id">{model.id}</div>
              {model.modalities?.length > 0 && (
                <div className="model-modalities">
                  {model.modalities.slice(0, 4).map((m) => (
                    <span key={m} className="modality-tag">
                      {m}
                    </span>
                  ))}
                </div>
              )}
              {model.description && (
                <p className="model-result-desc">{model.description}</p>
              )}
            </button>
          );
        })}
        {!loading && !error && results.length === 0 && (
          <div className="model-empty">No models matched “{query}”.</div>
        )}
      </div>
    </div>
  );
}
