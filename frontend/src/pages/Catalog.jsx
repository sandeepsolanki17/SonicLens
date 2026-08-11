import { useEffect, useState } from 'react';
import { api } from '../api';
import ProductCard from '../components/ProductCard';

const PAGE_SIZE = 12;

export default function Catalog() {
  const [meta, setMeta] = useState(null);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [minRating, setMinRating] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => { api.metadata().then(setMeta).catch(() => {}); }, []);

  useEffect(() => {
    setLoading(true);
    const t = setTimeout(() => {
      api.products({
        search: search || undefined,
        category: category || undefined,
        min_rating: minRating || undefined,
        page,
        page_size: PAGE_SIZE,
      }).then(setData).finally(() => setLoading(false));
    }, 200);
    return () => clearTimeout(t);
  }, [search, category, minRating, page]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <div className="container section">
      <div className="section-head">
        <span className="eyebrow">Full catalog</span>
        <h2>Browse every audio product</h2>
      </div>

      <div className="filter-bar">
        <input
          type="text" placeholder="Search by name or brand"
          value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }}
        />
        <select value={category} onChange={(e) => { setCategory(e.target.value); setPage(1); }}>
          <option value="">All categories</option>
          {meta?.categories.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={minRating} onChange={(e) => { setMinRating(e.target.value); setPage(1); }}>
          <option value="">Any rating</option>
          <option value="4">4+ stars</option>
          <option value="4.5">4.5+ stars</option>
        </select>
      </div>

      {loading && (
        <div className="catalog-grid">
          {Array.from({ length: 8 }).map((_, i) => <div key={i} className="skeleton" style={{ height: 200 }} />)}
        </div>
      )}

      {!loading && data && data.items.length === 0 && (
        <div className="empty-state card">
          <h3>No products match those filters</h3>
          <p className="faint">Try a broader search or clear a filter.</p>
        </div>
      )}

      {!loading && data && data.items.length > 0 && (
        <>
          <div className="catalog-grid">
            {data.items.map((p, i) => <ProductCard key={p.product_id} product={p} index={i} />)}
          </div>
          <div className="pagination">
            <button className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
            <span className="faint">Page {page} of {totalPages} &middot; {data.total} products</span>
            <button className="btn btn-secondary btn-sm" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</button>
          </div>
        </>
      )}
    </div>
  );
}
