import { NavLink } from "react-router-dom";
import { Activity, Brain, CircleHelp, LayoutDashboard, ShieldCheck } from "lucide-react";

export default function Navigation() {
  return (
    <aside className="sidebar">
      <a className="brand" href="/" aria-label="NeuroSeg, accueil">
        <span className="brand-mark">
          <Brain size={23} strokeWidth={2.2} />
        </span>
        <span>
          <strong>NeuroSeg</strong>
          <small>BraTS 2019 · laboratoire</small>
        </span>
      </a>

      <div className="nav-caption">Espace de travail</div>
      <nav className="primary-nav" aria-label="Navigation principale">
        <NavLink to="/" end className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
          <LayoutDashboard size={18} />
          <span>Accueil</span>
        </NavLink>
        <NavLink
          to="/segmentation"
          className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
        >
          <Activity size={18} />
          <span>Segmentation</span>
        </NavLink>
      </nav>

      <div className="sidebar-bottom">
        <div className="sidebar-note">
          <ShieldCheck size={17} />
          <span>
            <strong>Traitement local</strong>
            <small>Les volumes restent sur cet ordinateur.</small>
          </span>
        </div>
        <div className="sidebar-disclaimer">
          <CircleHelp size={15} />
          <span>Outil pédagogique, pas un dispositif médical.</span>
        </div>
        <div className="sidebar-version">NeuroSeg · version 1.0</div>
      </div>
    </aside>
  );
}
