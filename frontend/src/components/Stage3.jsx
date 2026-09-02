import ReactMarkdown from 'react-markdown';
import './Stage1.css';
import './Stage3.css';

function shortName(model) {
  return model?.split('/')[1] || model;
}

export default function Stage3({ finalResponse }) {
  if (!finalResponse) {
    return null;
  }

  return (
    <section className="stage stage3">
      <header className="stage-header">
        <span className="stage-index">03</span>
        <div>
          <h3 className="stage-title">Final council answer</h3>
          <p className="stage-sub">
            Chairman synthesis · {shortName(finalResponse.model)}
          </p>
        </div>
      </header>

      <div className="final-response">
        <div className="final-text markdown-content">
          <ReactMarkdown>{finalResponse.response}</ReactMarkdown>
        </div>
      </div>
    </section>
  );
}
