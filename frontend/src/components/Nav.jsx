import { NavLink } from 'react-router-dom';
import Waveform from './Waveform';

const LINKS = [
  { to: '/', label: 'Overview', end: true },
  { to: '/recommend', label: 'Recommend' },
  { to: '/catalog', label: 'Catalog' },
  { to: '/insights', label: 'Insights' },
  { to: '/about', label: 'About' },
];

export default function Nav() {
  return (
    <header className="nav">
      <div className="container nav-inner">
        <NavLink to="/" className="nav-brand">
          <Waveform value={0.75} bars={5} height={18} />
          <span>SonicLens</span>
        </NavLink>
        <nav className="nav-links">
          {LINKS.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => (isActive ? 'active' : '')}>
              {l.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  );
}
