export default function About() {
  return (
    <div className="container">
      <div className="about-hero">
        <span className="eyebrow">About</span>
        <h1 style={{ fontSize: 38, marginTop: 12 }}>About SonicLens</h1>
        <p style={{ color: 'var(--ink-soft)', marginTop: 16, fontSize: 16.5, lineHeight: 1.7 }}>
          SonicLens is a personalized recommendation platform for audio products &mdash; headphones,
          earbuds, and speakers &mdash; built to show its full reasoning, not just a ranked list.
        </p>
      </div>

      <Section title="What is SonicLens?">
        <p>
          SonicLens recommends audio products by combining how people who bought similar things rated
          them (collaborative filtering) with what the products themselves are made of &mdash; category,
          price, and features (content-based filtering). The two signals are blended into a single
          hybrid ranking, with dedicated handling for users and products that don't have enough history yet.
        </p>
      </Section>

      <Section title="The Problem">
        <p>
          Audio products vary enormously in what actually matters to a buyer: noise cancellation for a
          commuter, battery life for travel, driver size for a studio setup. A single "top sellers" list
          ignores that variation, and a pure collaborative model fails completely for new users and new
          products with no interaction history yet.
        </p>
      </Section>

      <Section title="Dataset">
        <p>
          SonicLens is built to the shape of the Amazon Electronics Reviews dataset filtered to audio
          products (user ID, product ID, rating, review text, category, price, features). <strong>The
          catalog and interaction data in this build are synthetic</strong>, not real Amazon data: the
          environment this project was built in has no network access to Kaggle/Amazon dataset mirrors,
          so <code>backend/app/data/generate_dataset.py</code> generates a structurally realistic stand-in
          instead &mdash; long-tail product popularity, skewed rating distributions, and latent per-user
          taste vectors that genuinely drive collaborative structure, rather than random numbers. Every
          recommendation, score, and evaluation metric in this app is computed for real from that data;
          only the underlying dataset itself is synthetic. Swapping in the real dataset is a matter of
          matching its column names and re-running the artifact build (see the README).
        </p>
      </Section>

      <Section title="Our Approach">
        <p>
          Rather than picking one recommendation strategy, SonicLens runs collaborative filtering,
          content-based filtering, and a popularity baseline in parallel, then routes each request to
          whichever combination is trustworthy given the available data &mdash; falling back gracefully
          instead of guessing.
        </p>
      </Section>

      <Section title="Recommendation Engine">
        <p>
          <strong>Collaborative filtering</strong> uses TruncatedSVD matrix factorization over a
          mean-centered user-item ratings matrix, chosen over an ALS library because it keeps the
          dependency footprint to scikit-learn, trains fast at this scale, and degrades predictably for
          sparse users.
        </p>
        <p>
          <strong>Content-based filtering</strong> builds a TF-IDF vector over each product's features,
          description, category, and brand, concatenated with normalized price and one-hot category,
          then ranks by cosine similarity.
        </p>
      </Section>

      <Section title="Hybrid Recommendation">
        <p>
          The hybrid score blends the two: <code>hybrid = α · collaborative + (1 − α) · content</code>,
          with both components min-max normalized first so neither dominates purely from scale. α is
          not asserted from theory: an offline sweep across α &isin; {'{0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0}'}
          compares Precision@10 for each value (see the research notebook and the Insights page), and
          <code>build_artifacts.py</code> adopts whichever α wins by a meaningful margin &mdash; otherwise
          it keeps a conservative documented default. The exact α used for the current build, and the
          reasoning behind it, is shown transparently on the Insights page rather than hardcoded here.
        </p>
      </Section>

      <Section title="Cold-Start Strategy">
        <ul>
          <li><strong>New user:</strong> content similarity to stated preferences, blended with Bayesian-weighted popularity.</li>
          <li><strong>New product</strong> (fewer than 3 interactions): content-based similarity only &mdash; collaborative signal isn't trustworthy yet.</li>
          <li><strong>Existing user and product:</strong> full hybrid, collaborative plus content.</li>
        </ul>
      </Section>

      <Section title="Evaluation">
        <p>
          Precision@K and Recall@K are computed with a temporal leave-one-out split: each eligible
          user's most recent interaction is held out as the test item, models are trained only on
          earlier interactions, and a hit is counted when the held-out item appears in that user's
          top-K hybrid recommendations. See the Insights page for current numbers &mdash; they're computed
          from this dataset, not fabricated.
        </p>
      </Section>

      <Section title="Diversity & Coverage">
        <p>
          Intra-list diversity measures how varied a single recommendation list is (average pairwise
          dissimilarity between its items). Catalog coverage measures how much of the eligible catalog
          appears across a sample of recommendation lists, rather than the engine repeatedly surfacing
          the same narrow set of popular items.
        </p>
      </Section>

      <Section title="A/B Test Simulation">
        <p>
          The Insights page includes a simulated comparison of the popularity baseline against the
          hybrid recommender, replaying held-out historical interactions against both strategies and
          testing the difference with a two-proportion z-test. This is explicitly a historical
          simulation, not a randomized production experiment &mdash; the Insights page explains how a
          real one would be run.
        </p>
      </Section>

      <Section title="Technology Stack">
        <div className="tech-grid">
          <span className="tech-chip">React + Vite</span>
          <span className="tech-chip">FastAPI</span>
          <span className="tech-chip">scikit-learn</span>
          <span className="tech-chip">pandas / NumPy / SciPy</span>
          <span className="tech-chip">TruncatedSVD (collaborative)</span>
          <span className="tech-chip">TF-IDF + cosine similarity (content)</span>
          <span className="tech-chip">Docker + Nginx</span>
          <span className="tech-chip">joblib artifact caching</span>
        </div>
      </Section>

      <Section title="System Architecture">
        <p style={{ fontFamily: 'var(--font-mono)', fontSize: 13.5, lineHeight: 1.9 }}>
          React frontend &rarr; FastAPI backend &rarr; recommendation services layer &rarr;
          precomputed model artifacts (content similarity matrix, SVD factors, popularity table) &rarr;
          cleaned product and interaction data. Artifacts are built once offline and loaded at API
          startup, so recommendation requests don't recompute the whole pipeline.
        </p>
      </Section>

      <Section title="Future Improvements">
        <ul>
          <li>Swap in the real Amazon Electronics Reviews dataset when network access allows it.</li>
          <li>Add an implicit-feedback ALS model for larger-scale collaborative signal.</li>
          <li>Learn α per user segment instead of a single global default.</li>
          <li>Add session-based re-ranking using recent browsing, not just historical ratings.</li>
        </ul>
      </Section>

      <div className="about-section">
        <h2>Developed by</h2>
        <div className="developer-card card">
          <div className="developer-avatar">S</div>
          <div>
            <h3 style={{ fontSize: 20 }}>Solanki Sandeep</h3>
            <p className="faint" style={{ marginTop: 4 }}>Full-stack &amp; ML engineer &mdash; SonicLens</p>
          </div>
        </div>
      </div>
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div className="about-section">
      <h2>{title}</h2>
      {children}
    </div>
  );
}
