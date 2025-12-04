import { useState, useEffect } from 'react';
import { api } from '../api';
import './Settings.css';

export default function Settings({ onClose, onSettingsUpdate }) {
  const [settings, setSettings] = useState({
    council_models: [],
    chairman_model: '',
    api_key_configured: false,
    available_models: [],
  });
  const [selectedModels, setSelectedModels] = useState([]);
  const [chairmanModel, setChairmanModel] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      setLoading(true);
      const data = await api.getSettings();
      setSettings(data);
      setSelectedModels(data.council_models || []);
      setChairmanModel(data.chairman_model || '');
    } catch (error) {
      console.error('Failed to load settings:', error);
      setError('Failed to load settings');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      setSaving(true);
      setError('');
      setSuccess('');
      
      const updateData = {
        council_models: selectedModels,
        chairman_model: chairmanModel,
      };
      
      if (apiKey.trim()) {
        updateData.openrouter_api_key = apiKey.trim();
      }
      
      await api.updateSettings(updateData);
      setSuccess('Settings saved successfully! Please restart the backend for API key changes to take effect.');
      
      if (onSettingsUpdate) {
        onSettingsUpdate();
      }
      
      // Reload settings to get updated state
      setTimeout(() => {
        loadSettings();
      }, 500);
    } catch (error) {
      console.error('Failed to save settings:', error);
      setError(error.message || 'Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  const toggleModel = (modelId) => {
    setSelectedModels((prev) => {
      if (prev.includes(modelId)) {
        return prev.filter((id) => id !== modelId);
      } else {
        return [...prev, modelId];
      }
    });
  };

  const freeModels = settings.available_models?.filter((m) => m.pricing === 'free') || [];
  const paidModels = settings.available_models?.filter((m) => m.pricing === 'paid') || [];

  if (loading) {
    return (
      <div className="settings-overlay">
        <div className="settings-modal">
          <div className="settings-loading">Loading settings...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="settings-overlay" onClick={onClose}>
      <div className="settings-modal" onClick={(e) => e.stopPropagation()}>
        <div className="settings-header">
          <h2>Settings</h2>
          <button className="settings-close" onClick={onClose}>×</button>
        </div>

        <div className="settings-content">
          {error && <div className="settings-error">{error}</div>}
          {success && <div className="settings-success">{success}</div>}

          {/* API Key Section */}
          <div className="settings-section">
            <h3>OpenRouter API Key</h3>
            <div className="settings-field">
              <label>
                API Key:
                {settings.api_key_configured && !apiKey && (
                  <span className="settings-hint"> (Currently configured)</span>
                )}
              </label>
              <div className="api-key-input-wrapper">
                <input
                  type={showApiKey ? 'text' : 'password'}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder={settings.api_key_configured ? 'Leave blank to keep current' : 'sk-or-v1-...'}
                  className="settings-input"
                />
                <button
                  type="button"
                  className="toggle-api-key"
                  onClick={() => setShowApiKey(!showApiKey)}
                >
                  {showApiKey ? '👁️' : '👁️‍🗨️'}
                </button>
              </div>
              <p className="settings-description">
                Get your API key from <a href="https://openrouter.ai/keys" target="_blank" rel="noopener noreferrer">OpenRouter</a>
              </p>
            </div>
          </div>

          {/* Council Models Section */}
          <div className="settings-section">
            <h3>Council Models</h3>
            <p className="settings-description">
              Select which models will participate in Stage 1 and Stage 2
            </p>

            {freeModels.length > 0 && (
              <div className="models-group">
                <h4>Free Models</h4>
                <div className="models-list">
                  {freeModels.map((model) => (
                    <label key={model.id} className="model-checkbox">
                      <input
                        type="checkbox"
                        checked={selectedModels.includes(model.id)}
                        onChange={() => toggleModel(model.id)}
                      />
                      <span className="model-name">{model.name}</span>
                      <span className="model-id">({model.id})</span>
                    </label>
                  ))}
                </div>
              </div>
            )}

            {paidModels.length > 0 && (
              <div className="models-group">
                <h4>Paid Models</h4>
                <div className="models-list">
                  {paidModels.map((model) => (
                    <label key={model.id} className="model-checkbox">
                      <input
                        type="checkbox"
                        checked={selectedModels.includes(model.id)}
                        onChange={() => toggleModel(model.id)}
                      />
                      <span className="model-name">{model.name}</span>
                      <span className="model-id">({model.id})</span>
                    </label>
                  ))}
                </div>
              </div>
            )}

            {selectedModels.length === 0 && (
              <div className="settings-warning">
                ⚠️ Please select at least one council model
              </div>
            )}
          </div>

          {/* Chairman Model Section */}
          <div className="settings-section">
            <h3>Chairman Model</h3>
            <p className="settings-description">
              The model that synthesizes the final answer in Stage 3
            </p>
            <select
              value={chairmanModel}
              onChange={(e) => setChairmanModel(e.target.value)}
              className="settings-select"
            >
              <option value="">Select a chairman model</option>
              {settings.available_models?.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.name} ({model.id})
                </option>
              ))}
            </select>
            {!chairmanModel && (
              <div className="settings-warning">
                ⚠️ Please select a chairman model
              </div>
            )}
          </div>
        </div>

        <div className="settings-footer">
          <button
            className="settings-save-btn"
            onClick={handleSave}
            disabled={saving || selectedModels.length === 0 || !chairmanModel}
          >
            {saving ? 'Saving...' : 'Save Settings'}
          </button>
          <button className="settings-cancel-btn" onClick={onClose}>
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}

