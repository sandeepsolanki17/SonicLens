/**
 * Signature motif: a waveform of vertical bars. Used both decoratively
 * (hero, nav) and functionally as a real data encoding of a
 * recommendation score / similarity value (bar heights derive from the
 * `value` prop, 0-1).
 */
export default function Waveform({ value, bars = 24, height = 28, animated = false, label }) {
  const seed = Math.round((value ?? 0.5) * 1000);
  const heights = Array.from({ length: bars }, (_, i) => {
    const wobble = Math.sin((i * 12.9898 + seed) * 0.7) * 0.5 + 0.5;
    const centerBoost = 1 - Math.abs(i - bars / 2) / (bars / 2) * 0.35;
    const v = value != null ? value : 0.5;
    return Math.max(0.12, Math.min(1, v * centerBoost * (0.55 + wobble * 0.6)));
  });

  return (
    <div
      className={`waveform${animated ? ' waveform-animated' : ''}`}
      style={{ height }}
      role="img"
      aria-label={label || `score ${Math.round((value ?? 0) * 100)} percent`}
    >
      {heights.map((h, i) => (
        <span key={i} style={{ height: `${h * 100}%`, animationDelay: `${i * 22}ms` }} />
      ))}
    </div>
  );
}
