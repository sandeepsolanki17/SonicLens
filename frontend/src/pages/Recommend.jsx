import { useEffect, useState } from 'react';
import { api } from '../api';
import RecommendationCard from '../components/RecommendationCard';

const MODES = [
  { id: 'product', label: 'Because I liked...' },
  { id: 'profile', label: 'My preferences' },
  { id: 'cold', label: "I'm new here" },
];

export default function Recommend() {
  const [mode, setMode] = useState('product');
  const [meta, setMeta] = useState(null);
  const [products, setProducts] = useState([]);
  const [productQuery, setProductQuery] = useState('');
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [userId, setUserId] = useState('');

  const [category, setCategory] = useState('');
  const [priceMin, setPriceMin] = useState('');
  const [priceMax, setPriceMax] = useState('');
  const [featureInput, setFeatureInput] = useState('');

  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.metadata().then(setMeta).catch(() => {});
  }, []);

  useEffect(() => {
    const t = setTimeout(() => {
      if (productQuery.trim().length > 1) {
        api.products({ search: productQuery, page_size: 6 }).then((r) => setProducts(r.items)).catch(() => {});
      } else {
        setProducts([]);
      }
    }, 250);
    return () => clearTimeout(t);
  }, [productQuery]);

  const allFeatures = new Set();
  // best-effort feature vocabulary from a couple of well-known audio terms
  const commonFeatures = [
    'Active Noise Cancellation', 'Bluetooth 5.3', 'IPX5 Water Resistance',
    'Wireless Charging Case', 'Voice Assistant Built-in', 'Hi-Res Audio Certified',
    '360-Degree Sound', 'Multi-Room Audio',
  ];

  async function runRecommendation() {
    setLoading(true);
    setError(null);
    setResults(null);
    try {
      let res;
      if (mode === 'product') {
        if (!selectedProduct) throw new Error('Pick a product first.');
        res = await api.recommendByProduct({
          product_id: selectedProduct.product_id,
          user_id: userId || null,
          top_k: 9,
        });
      } else if (mode === 'profile') {
        res = await api.recommendByProfile({
          category: category || null,
          price_min: priceMin ? Number(priceMin) : null,
          price_max: priceMax ? Number(priceMax) : null,
          preferred_features: featureInput ? [featureInput] : [],
          top_k: 9,
        });
      } else {
        res = await api.recommendColdStart({
          category: category || null,
          price_min: priceMin ? Number(priceMin) : null,
          price_max: priceMax ? Number(priceMax) : null,
          top_k: 9,
        });
      }
      setResults(res);
    } catch (err) {
      setError(err.message || 'Something went wrong.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container section">
      <div className="section-head">
        <span className="eyebrow">Recommendation experience</span>
        <h2>Find what to listen on next</h2>
      </div>

      <div className="mode-tabs" role="tablist">
        {MODES.map((m) => (
          <button
            key={m.id}
            role="tab"
            aria-selected={mode === m.id}
            className={`mode-tab ${mode === m.id ? 'active' : ''}`}
            onClick={() => { setMode(m.id); setResults(null); setError(null); }}
          >
            {m.label}
          </button>
        ))}
      </div>

      <div className="rec-panel card">
        {mode === 'product' && (
          <div className="form-grid">
            <label className="field">
              <span>Search a product</span>
              <input
                type="text"
                placeholder="e.g. wireless earbuds, Sonora, Modal..."
                value={productQuery}
                onChange={(e) => { setProductQuery(e.target.value); setSelectedProduct(null); }}
              />
            </label>
            {products.length > 0 && !selectedProduct && (
              <div className="search-results">
                {products.map((p) => (
                  <button key={p.product_id} className="search-result" onClick={() => { setSelectedProduct(p); setProductQuery(p.name); setProducts([]); }}>
                    <span>{p.name}</span>
                    <span className="faint">{p.category} &middot; ${p.price.toFixed(2)}</span>
                  </button>
                ))}
              </div>
            )}
            {selectedProduct && (
              <div className="selected-chip">
                Recommending based on <strong>{selectedProduct.name}</strong>
                <button className="link-btn" onClick={() => { setSelectedProduct(null); setProductQuery(''); }}>change</button>
              </div>
            )}
            <label className="field">
              <span>Your user ID <span className="faint">(optional &mdash; personalizes with collaborative signal)</span></span>
              <input type="text" placeholder="e.g. U00001" value={userId} onChange={(e) => setUserId(e.target.value)} />
            </label>
          </div>
        )}

        {mode === 'profile' && (
          <div className="form-grid">
            <ProfileFields meta={meta} category={category} setCategory={setCategory}
              priceMin={priceMin} setPriceMin={setPriceMin} priceMax={priceMax} setPriceMax={setPriceMax}
              featureInput={featureInput} setFeatureInput={setFeatureInput} commonFeatures={commonFeatures} />
          </div>
        )}

        {mode === 'cold' && (
          <div className="form-grid">
            <p className="faint" style={{ gridColumn: '1 / -1' }}>
              No purchase history needed. We'll rank by content similarity to your stated preferences and Bayesian-weighted popularity within them.
            </p>
            <label className="field">
              <span>Category</span>
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="">Any category</option>
                {meta?.categories.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </label>
            <label className="field">
              <span>Price min</span>
              <input type="number" value={priceMin} onChange={(e) => setPriceMin(e.target.value)} placeholder="$0" />
            </label>
            <label className="field">
              <span>Price max</span>
              <input type="number" value={priceMax} onChange={(e) => setPriceMax(e.target.value)} placeholder="$500" />
            </label>
          </div>
        )}

        <button className="btn btn-accent" onClick={runRecommendation} disabled={loading}>
          {loading ? 'Scoring...' : 'Get recommendations'}
        </button>
        {error && <p className="error-text">{error}</p>}
      </div>

      {loading && (
        <div className="rec-grid">
          {Array.from({ length: 6 }).map((_, i) => <div key={i} className="skeleton" style={{ height: 280 }} />)}
        </div>
      )}

      {results && !loading && (
        <>
          {results.items.length === 0 ? (
            <div className="empty-state card">
              <h3>No matches yet</h3>
              <p className="faint">Try widening your price range or choosing a different category.</p>
            </div>
          ) : (
            <div className="rec-grid">
              {results.items.map((item, i) => (
                <RecommendationCard key={item.product.product_id} item={item} index={i} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

function ProfileFields({ meta, category, setCategory, priceMin, setPriceMin, priceMax, setPriceMax, featureInput, setFeatureInput, commonFeatures }) {
  return (
    <>
      <label className="field">
        <span>Product type</span>
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">Any category</option>
          {meta?.categories.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
      </label>
      <label className="field">
        <span>Price min</span>
        <input type="number" value={priceMin} onChange={(e) => setPriceMin(e.target.value)} placeholder="$0" />
      </label>
      <label className="field">
        <span>Price max</span>
        <input type="number" value={priceMax} onChange={(e) => setPriceMax(e.target.value)} placeholder="$500" />
      </label>
      <label className="field">
        <span>A feature that matters to you</span>
        <select value={featureInput} onChange={(e) => setFeatureInput(e.target.value)}>
          <option value="">No preference</option>
          {commonFeatures.map((f) => <option key={f} value={f}>{f}</option>)}
        </select>
      </label>
    </>
  );
}
