import Waveform from './Waveform';

const STRATEGY_LABELS = {
  hybrid: 'Hybrid match',
  content_based: 'Content match',
  content_based_cold_product: 'New product · content match',
  preference_profile: 'Profile match',
  cold_start_new_user: 'New user pick',
};

export default function RecommendationCard({ item, index = 0 }) {
  const { product, score, reason, strategy } = item;
  return (
    <article className="rec-card fade-up" style={{ animationDelay: `${index * 60}ms` }}>
      <div className="rec-card-top">
        <span className="chip">{STRATEGY_LABELS[strategy] || strategy}</span>
        <span className="rec-score">
          <Waveform value={score} bars={14} height={16} animated />
          <span className="rec-score-num">{Math.round(score * 100)}</span>
        </span>
      </div>

      <h3 className="rec-card-name">{product.name}</h3>
      <p className="rec-card-meta">
        {product.brand} &middot; {product.category} &middot; {product.price_band.replace('_', '-').replace('plus', '+')}
      </p>

      <div className="rec-card-stats">
        <span>{'★'.repeat(Math.round(product.avg_rating))}<span className="faint">{'★'.repeat(5 - Math.round(product.avg_rating))}</span></span>
        <span className="faint">{product.avg_rating.toFixed(1)} ({product.review_count} reviews)</span>
        <span className="rec-card-price">${product.price.toFixed(2)}</span>
      </div>

      <div className="rec-card-features">
        {product.features.slice(0, 3).map((f) => (
          <span className="chip chip-sm" key={f}>{f}</span>
        ))}
      </div>

      <p className="rec-card-reason">{reason}</p>
    </article>
  );
}
