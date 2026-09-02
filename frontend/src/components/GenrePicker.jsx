import { useEffect, useState } from 'react';
import { api } from '../api';
import './GenrePicker.css';

const SUGGESTIONS = [
  'law',
  'video',
  'code',
  'medical',
  'math',
  'writing',
  'finance',
  'science',
];

function shortName(id) {
  if (!id) return '';
  return id.split('/')[1] || id;
}

export default function GenrePicker({
  selection,
  onSelectionChange,
  disabled,
}) {
  const [query, setQuery] = useState(selection?.genre || '');
  const [matches, setMatches] = useState([]);
  const [genres, setGenres] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      setLoading(true);
      setError(null);
      try {
        const result = await api.searchModels(query);
        if (cancelled) return;
        setMatches(result.matches || []);
        setGenres(result.genres || []);
        if (query.trim() && result.selection) {
          onSelectionChange({
            genre: result.genre || query.trim(),
            council_models: result.selection.council_models || [],
            chairman_model: result.selection.chairman_model || null,
            council: result.selection.council || [],
            chairman: result.selection.chairman || null,
          });
        }
      } catch (err) {
        if (!cancelled) setError(err.message || 'Search failed');
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    const t = setTimeout(run, query ? 220 : 0);
    return () => {
      cancelled = true;
      clearTimeout(t);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query]);

  const toggleModel = (modelId) => {
    const current = selection?.council_models || [];
    const exists = current.includes(modelId);
    let next = exists
      ? current.filter((id) => id !== modelId)
      : [...current, modelId];
    if (next.length === 0) return;

    let chairman = selection?.chairman_model;
    if (!next.includes(chairman)) {
      chairman = next[0];
    }

    onSelectionChange({
      ...(selection || {}),
      genre: selection?.genre || query || null,
      council_models: next,
      chairman_model: chairman,
      council: (matches.length ? matches : selection?.council || [])
        .filter((m) => next.includes(m.id))
        .map((m) => ({
          id: m.id,
          name: m.name,
          match_reason: m.match_reason,
          domain_score: m.domain_score,
        })),
      chairman: {
        id: chairman,
        name: shortName(chairman),
      },
    });
  };

  const setChairman = (modelId) => {
    if (!(selection?.council_models || []).includes(modelId)) return;
    onSelectionChange({
      ...selection,
      chairman_model: modelId,
      chairman: { id: modelId, name: shortName(modelId) },
    });
  };

  const clearGenre = () => {
    setQuery('');
    onSelectionChange(null);
  };

  return (
    <section className="genre-picker">
      <header className="genre-picker-header">
        <div>
          <p className="genre-kicker">Domain focus</p>
          <h3 className="genre-title">Find models by topic</h3>
        </div>
        {selection?.genre && (
          <button type="button" className="text-btn" onClick={clearGenre} disabled={disabled}>
            Clear
          </button>
        )}
      </header>

      <label className="genre-search-label" htmlFor="genre-search">
        Search genre or specialty
      </label>
      <input
        id="genre-search"
        className="genre-search"
        type="search"
        placeholder="e.g. law, video, code, medical…"
        value={query}
        disabled={disabled}
        onChange={(e) => setQuery(e.target.value)}
      />

      <div className="genre-suggestions">
        {SUGGESTIONS.map((g) => (
          <button
            key={g}
            type="button"
            className={`suggestion ${query.toLowerCase() === g ? 'active' : ''}`}
            disabled={disabled}
            onClick={() => setQuery(g)}
          >
            {g}
          </button>
        ))}
      </div>

      {loading && <p className="genre-status">Matching models…</p>}
      {error && <p className="genre-error">{error}</p>}

      {selection?.council_models?.length > 0 && (
        <div className="selection-summary">
          <p className="selection-label">
            Selected council
            {selection.genre ? ` · ${selection.genre}` : ''}
          </p>
          <ul className="selection-list">
            {selection.council_models.map((id) => (
              <li key={id}>
                <button
                  type="button"
                  className={`selection-chip ${
                    selection.chairman_model === id ? 'chair' : ''
                  }`}
                  onClick={() => setChairman(id)}
                  disabled={disabled}
                  title="Click to set as chairman"
                >
                  {shortName(id)}
                  {selection.chairman_model === id ? ' · chair' : ''}
                </button>
              </li>
            ))}
          </ul>
          <p className="selection-hint">Click a model to make it chairman. Toggle below to adjust seats.</p>
        </div>
      )}

      {query.trim() && matches.length > 0 && (
        <div className="match-list">
          <p className="selection-label">Ranked for “{query.trim()}”</p>
          <ul>
            {matches.slice(0, 10).map((m) => {
              const selected = (selection?.council_models || []).includes(m.id);
              return (
                <li key={m.id}>
                  <button
                    type="button"
                    className={`match-row ${selected ? 'selected' : ''}`}
                    onClick={() => toggleModel(m.id)}
                    disabled={disabled}
                  >
                    <span className="match-name">{m.name || shortName(m.id)}</span>
                    <span className="match-meta">
                      {m.domain_score != null
                        ? `${m.domain_score}/10`
                        : m.match_reason || 'match'}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      )}

      {!query.trim() && genres.length > 0 && (
        <p className="genre-status">
          {genres.length} domains in catalog · try “law” or “video”
        </p>
      )}
    </section>
  );
}
