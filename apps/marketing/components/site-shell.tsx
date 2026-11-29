import Link from "next/link";
import { ArrowUpRight, CodeXml } from "lucide-react";

export function Brand() {
  return (
    <Link className="brand" href="/" aria-label="Fravli home">
      <img src="/fravli-mark.svg" width="38" height="38" alt="" />
      <span>
        fravli<span className="brand-dot">.</span>
      </span>
    </Link>
  );
}
export function Header() {
  return (
    <header className="site-header">
      <div className="container header-inner">
        <Brand />
        <nav aria-label="Main navigation">
          <Link className="nav-link" href="/how-it-works">
            How it works
          </Link>
          <a className="button button-small" href="/studio/new">
            Open studio <ArrowUpRight size={16} aria-hidden="true" />
          </a>
        </nav>
      </div>
    </header>
  );
}
export function Footer() {
  return (
    <footer className="site-footer container">
      <div>
        <Brand />
        <p>A little clarity. A better story.</p>
      </div>
      <nav aria-label="Footer navigation">
        <Link href="/how-it-works">How it works</Link>
        <Link href="/privacy">Privacy & control</Link>
        <a href="https://github.com/syedmouaazfarrukh/fravli">
          GitHub <CodeXml size={15} aria-hidden="true" />
        </a>
      </nav>
      <span className="footer-note">Built for a closer look.</span>
    </footer>
  );
}
export function StudioLink({
  children = "Take a closer look",
}: {
  children?: React.ReactNode;
}) {
  return (
    <a className="button" href="/studio/new">
      {children}
      <ArrowUpRight size={18} aria-hidden="true" />
    </a>
  );
}
