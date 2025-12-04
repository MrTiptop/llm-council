import { useState, useEffect } from 'react';
import './ErrorToast.css';

export default function ErrorToast({ message, onClose, duration = 5000 }) {
  const [visible, setVisible] = useState(true);

  useEffect(() => {
    if (duration > 0) {
      const timer = setTimeout(() => {
        setVisible(false);
        setTimeout(onClose, 300); // Wait for fade-out animation
      }, duration);

      return () => clearTimeout(timer);
    }
  }, [duration, onClose]);

  if (!visible) return null;

  return (
    <div className="error-toast" role="alert">
      <div className="error-toast-content">
        <span className="error-toast-icon">⚠️</span>
        <span className="error-toast-message">{message}</span>
        <button className="error-toast-close" onClick={() => {
          setVisible(false);
          setTimeout(onClose, 300);
        }} aria-label="Close error">×</button>
      </div>
    </div>
  );
}

