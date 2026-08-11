export default function ProductCard({ product, onSelect, index = 0 }) {
  return (
    <article className="product-card fade-up" style={{ animationDelay: `${(index % 12) * 40}ms` }}>
      <div className="product-card-top">
        <span className="chip chip-sm">{product.category}</span>
        <span className="product-card-price">${product.price.toFixed(2)}</span>
      </div>
      <h4>{product.name}</h4>
      <p className="faint">{product.brand}</p>
      <p className="product-card-rating">
        {'★'.repeat(Math.round(product.avg_rating))}<span className="faint">{'★'.repeat(5 - Math.round(product.avg_rating))}</span>{' '}
        <span className="faint">{product.avg_rating.toFixed(1)} ({product.review_count})</span>
      </p>
      <div className="rec-card-features">
        {product.features.slice(0, 2).map((f) => (
          <span className="chip chip-sm" key={f}>{f}</span>
        ))}
      </div>
      {onSelect && (
        <button className="btn btn-secondary btn-sm" onClick={() => onSelect(product)}>
          Recommend from this
        </button>
      )}
    </article>
  );
}
