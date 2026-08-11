import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import Waveform from '../components/Waveform';

export default function Home() {
  const [meta, setMeta] = useState(null);
  const [health, setHealth] = useState(null);
  const [evalData, setEvalData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([api.metadata(), api.health(), api.evaluation()])
      .then(([m, h, e]) => { setMeta(m); setHealth(h); setEvalData(e); })
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div>
      <section className="hero">
        <div className="container hero-inner">
          <div className="hero-copy">
            <span className="eyebrow">Audio product intelligence</span>
            <h1>Recommendations tuned to how people actually listen.</h1>
            <p className="hero-sub">
              SonicLens blends collaborative filtering, content similarity, and
              cold-start handling into one hybrid engine &mdash; then shows its
              work: real scores, real evaluation, real coverage.
            </p>
            <div className="hero-actions">
              <Link to="/recommend" className="btn btn-accent">Get recommendations</Link>
              <Link to="/insights" className="btn btn-secondary">See how it performs</Link>
            </div>
          </div>
          <div className="hero-visual card">
            <span className="eyebrow">Engine status</span>
            {error && <p className="error-text">{error}</p>}
            {!meta && !error && <div className="skeleton" style={{ height: 180 }} />}
            {meta && (
              <>
                <div className="status-row">
                  <span className={`status-dot ${health?.status === 'ok' ? 'status-ok' : ''}`} />
                  <span>{health?.status === 'ok' ? 'Models loaded and serving' : 'Loading models'}</span>
                </div>
                <div className="stat-grid">
                  <Stat label="Products" value={meta.n_products} />
                  <Stat label="Interactions" value={meta.n_interactions.toLocaleString()} />
                  <Stat label="Users" value={meta.n_users.toLocaleString()} />
                  <Stat label="Categories" value={meta.categories.length} />
                </div>
                {evalData && (
                  <div className="hero-metric">
                    <Waveform value={evalData.precision_at_k * 8} bars={20} height={30} animated />
                    <div>
                      <div className="hero-metric-num">{(evalData.precision_at_k * 100).toFixed(1)}%</div>
                      <div className="faint">Precision@{evalData.k} &middot; leave-one-out eval</div>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </section>

      <section className="container section">
        <div className="section-head">
          <span className="eyebrow">The pipeline</span>
          <h2>Three ways in, one hybrid ranking</h2>
        </div>
        <div className="feature-grid">
          <FeatureCard
            n="01"
            title="Product-based"
            body="Pick a product you like and we surface others with related audio features, price positioning, and taste signal from similar listeners."
          />
          <FeatureCard
            n="02"
            title="Preference profile"
            body="Tell us category, budget, and the features that matter, no history required, and content similarity does the matching."
          />
          <FeatureCard
            n="03"
            title="New listener"
            body="Cold-start recommendations lean on content similarity and Bayesian-weighted popularity so new users still get a strong first list."
          />
        </div>
      </section>

      <section className="container section section-tight">
        <div className="method-strip">
          <MethodPoint label="Collaborative" detail="TruncatedSVD matrix factorization over mean-centered ratings" />
          <MethodPoint label="Content-based" detail="TF-IDF + price + category, cosine similarity" />
          <MethodPoint label="Hybrid" detail="α · collaborative + (1−α) · content, α tuned via offline sweep" />
          <MethodPoint label="Evaluated" detail="Precision@K / Recall@K, diversity, coverage, A/B simulation" />
        </div>
      </section>
    </div>
  );
}

function Stat({ label, value }) {
  return (
    <div className="stat">
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

function FeatureCard({ n, title, body }) {
  return (
    <div className="feature-card card">
      <span className="feature-n">{n}</span>
      <h3>{title}</h3>
      <p className="faint">{body}</p>
    </div>
  );
}

function MethodPoint({ label, detail }) {
  return (
    <div className="method-point">
      <div className="method-label">{label}</div>
      <div className="faint">{detail}</div>
    </div>
  );
}
