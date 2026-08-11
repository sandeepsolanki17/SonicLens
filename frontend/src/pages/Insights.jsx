import { useEffect, useState } from 'react';
import { api } from '../api';
import Waveform from '../components/Waveform';

export default function Insights() {
  const [evalData, setEvalData] = useState(null);
  const [ab, setAb] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([api.evaluation(), api.abTest()])
      .then(([e, a]) => { setEvalData(e); setAb(a); })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="container section"><p className="error-text">{error}</p></div>;
  if (!evalData || !ab) {
    return (
      <div className="container section">
        <div className="metric-grid">
          {Array.from({ length: 4 }).map((_, i) => <div key={i} className="skeleton" style={{ height: 120 }} />)}
        </div>
      </div>
    );
  }

  return (
    <div className="container section">
      <div className="section-head">
        <span className="eyebrow">Evaluation &amp; experimentation</span>
        <h2>How the engine actually performs</h2>
      </div>

      <div className="metric-grid">
        <Metric label={`Precision@${evalData.k}`} value={`${(evalData.precision_at_k * 100).toFixed(1)}%`} score={evalData.precision_at_k * 8} />
        <Metric label={`Recall@${evalData.k}`} value={`${(evalData.recall_at_k * 100).toFixed(1)}%`} score={evalData.recall_at_k * 8} />
        <Metric label="Intra-list diversity" value={evalData.avg_intra_list_diversity.toFixed(2)} score={evalData.avg_intra_list_diversity} />
        <Metric label="Catalog coverage" value={`${(evalData.catalog_coverage * 100).toFixed(1)}%`} score={evalData.catalog_coverage} />
      </div>

      <div className="methodology-box">
        <strong>Evaluation methodology:</strong> {evalData.methodology} Evaluated on {evalData.n_test_users} held-out users,
        counting a hit when the held-out item (rated {evalData.relevance_threshold}+ stars) appears in the top-{evalData.k} list.
      </div>
      {evalData.alpha_sweep && (
        <div className="methodology-box">
          <strong>Hybrid weight (α) sweep:</strong> {evalData.alpha_sweep.decision} Documented starting default: α = {evalData.alpha_sweep.documented_default}.
          <div className="alpha-sweep-row">
            {evalData.alpha_sweep.sweep.map((s) => (
              <div key={s.alpha} className={`alpha-sweep-bar ${s.alpha === evalData.alpha_sweep.chosen_alpha ? 'chosen' : ''}`}>
                <div className="alpha-sweep-fill" style={{ height: `${Math.max(6, s.precision_at_k * 800)}px` }} />
                <span className="faint">{s.alpha}</span>
              </div>
            ))}
          </div>
          <p className="faint" style={{ marginTop: 8 }}>Bars show Precision@10 at each tested α; highlighted bar is the α this build adopted.</p>
        </div>
      )}
      <div className="methodology-box">
        <strong>Diversity &amp; coverage:</strong> Intra-list diversity is the average pairwise dissimilarity (1 &minus; cosine similarity)
        between items in a recommendation list &mdash; higher means less repetitive lists. Coverage is the share of the
        eligible catalog ({evalData.n_lists_sampled} sampled lists) that appears across recommendations at all, rather than
        the engine repeatedly surfacing the same narrow set.
      </div>

      <div className="section-head" style={{ marginTop: 48 }}>
        <span className="eyebrow">A/B simulation</span>
        <h2>Popularity baseline vs. hybrid</h2>
      </div>

      <div className="disclaimer-box">{ab.disclaimer}</div>

      <div className="ab-panel card">
        <div className="ab-side">
          <h4>{ab.control.name} <span className="faint">(control)</span></h4>
          <div className="ab-rate">{(ab.control.engagement_rate * 100).toFixed(1)}%</div>
          <Waveform value={ab.control.engagement_rate * 10} bars={16} height={22} />
          <p className="faint">{ab.control.hits} hits out of {ab.n_users} test users</p>
        </div>
        <div className="ab-side">
          <h4>{ab.treatment.name} <span className="faint">(treatment)</span></h4>
          <div className="ab-rate" style={{ color: 'var(--accent)' }}>{(ab.treatment.engagement_rate * 100).toFixed(1)}%</div>
          <Waveform value={ab.treatment.engagement_rate * 10} bars={16} height={22} />
          <p className="faint">{ab.treatment.hits} hits out of {ab.n_users} test users</p>
        </div>
      </div>

      <div className="methodology-box">
        Simulated lift: <strong>{ab.simulated_lift_pct != null ? `${ab.simulated_lift_pct}%` : 'n/a'}</strong> &middot;
        Test: {ab.statistical_test} &middot; z = {ab.z_statistic} &middot; p = {ab.p_value}
        <br /><br />
        {ab.interpretation}
      </div>

      <div className="about-section" style={{ borderTop: 'none', paddingTop: 8 }}>
        <h2>How a real production A/B test would work</h2>
        <p>
          A genuine experiment would randomly assign incoming users to control or treatment at the
          session or account level, run for a pre-registered duration long enough to reach the
          statistical power calculated from expected effect size and traffic, and track a single
          primary metric (e.g. click-through or add-to-cart rate) alongside guardrail metrics like
          return rate and support tickets. Results would be reported with confidence intervals, checked
          for novelty effects that fade after the first week, and broken out by user segment before
          being treated as conclusive &mdash; monitored throughout for sample ratio mismatch and other
          instrumentation issues.
        </p>
      </div>
    </div>
  );
}

function Metric({ label, value, score }) {
  return (
    <div className="metric-card card">
      <Waveform value={Math.min(1, score)} bars={12} height={18} />
      <div className="metric-value">{value}</div>
      <div className="metric-label">{label}</div>
    </div>
  );
}
