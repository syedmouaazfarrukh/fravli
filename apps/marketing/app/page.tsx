import Link from "next/link";
import {
  ArrowDown,
  ArrowRight,
  ScanFace,
  Split,
  ScanLine,
  Upload,
  ListFilter,
  MousePointer2,
  ShieldCheck,
  CircleDot,
} from "lucide-react";
import { StudioLink } from "../components/site-shell";

const checks = [
  {
    icon: ScanFace,
    title: "The same character. Every shot.",
    body: "Look for changes in faces, hair and clothing that can pull a viewer out of the story.",
    label: "Character consistency",
  },
  {
    icon: Split,
    title: "Keep the little things connected.",
    body: "Inspect props, settings and lighting across cuts. The details are part of the story, too.",
    label: "Continuity",
  },
  {
    icon: ScanLine,
    title: "Find the frame worth another look.",
    body: "Review visual anomalies with a source time and a clear explanation, then make your own call.",
    label: "Visual defects",
  },
];
export default function Home() {
  return (
    <main id="main">
      <section className="hero container">
        <div className="eyebrow">
          <span className="status-dot" /> EARLY PREVIEW · YOUR VIDEO, A CLOSER
          LOOK
        </div>
        <h1>
          Catch the break
          <br />
          in the{" "}
          <span className="story-word">
            story.
            <svg viewBox="0 0 320 24" aria-hidden="true">
              <path d="M5 17C82 2 203 1 313 12M22 22C122 11 219 11 298 17" />
            </svg>
          </span>
        </h1>
        <p className="hero-intro">
          You see the big picture.
          <br className="mobile-break" /> Fravli helps you inspect the details.
          <br />
          Review your video, explore the evidence, and find the moments worth
          another look.
        </p>
        <div className="hero-actions">
          <StudioLink>Open the studio</StudioLink>
          <Link className="text-link" href="/how-it-works">
            See how it works <ArrowRight size={17} aria-hidden="true" />
          </Link>
        </div>
        <p className="hero-note">
          No account needed · Demo mode clearly labelled
        </p>
        <div className="preview-wrap">
          <div className="preview-annotation">
            A second pair of eyes.
            <svg viewBox="0 0 65 64" aria-hidden="true">
              <path d="M5 4C7 44 32 53 57 49M44 39l14 10-12 11" />
            </svg>
          </div>
          <div className="product-preview">
            <div className="preview-chrome">
              <span className="window-dots">
                <i />
                <i />
                <i />
              </span>
              <span>fravli / studio</span>
              <span className="concept-label">Design concept</span>
            </div>
            <img
              src="/studio-concept.png"
              width="1586"
              height="992"
              alt="Illustrative Fravli studio concept with a portrait video, timeline and an expanded continuity note comparing two frames. This is a design reference, not a live review."
              fetchPriority="high"
            />
          </div>
          <div className="preview-caption">
            <span>
              <CircleDot size={14} aria-hidden="true" /> Illustrative findings,
              not an accuracy result.
            </span>
            <a href="#closer-look">
              Explore the approach <ArrowDown size={14} aria-hidden="true" />
            </a>
          </div>
        </div>
      </section>
      <section id="closer-look" className="checks-section">
        <div className="container">
          <div className="section-heading">
            <p className="eyebrow">THE SMALL DETAILS MAKE THE STORY</p>
            <h2>
              Less scrubbing.
              <br />
              More seeing.
            </h2>
            <p>
              A workspace built around evidence.
              <br />
              Every finding is a place to start looking.
            </p>
          </div>
          <div className="check-grid">
            {checks.map(({ icon: Icon, title, body, label }, i) => (
              <article className="check-card" key={label}>
                <div className="check-top">
                  <span className="icon-tile">
                    <Icon size={24} strokeWidth={1.6} aria-hidden="true" />
                  </span>
                  <span className="index">0{i + 1}</span>
                </div>
                <p className="card-label">{label}</p>
                <h3>{title}</h3>
                <p>{body}</p>
              </article>
            ))}
          </div>
          <p className="coverage-footnote">
            Coverage depends on the selected review profile. Lip-sync is not
            assessed in the initial preview. Suggestions always need your
            review.
          </p>
        </div>
      </section>
      <section className="workflow-section container">
        <div className="workflow-title">
          <p className="eyebrow">FROM UPLOAD TO UNDERSTANDING</p>
          <h2>
            A review you can
            <br />
            actually review.
          </h2>
          <p>
            No mysterious score. Just notes, source moments, and room for your
            judgment.
          </p>
          <Link className="text-link" href="/how-it-works">
            Inside the workflow <ArrowRight size={17} aria-hidden="true" />
          </Link>
        </div>
        <div className="step-list">
          {[
            {
              Icon: Upload,
              title: "Bring your video",
              body: "Upload an episode. Portrait or landscape, your video stays the starting point.",
            },
            {
              Icon: ListFilter,
              title: "See what deserves attention",
              body: "Explore timecoded notes by category and severity, with incomplete checks made visible.",
            },
            {
              Icon: MousePointer2,
              title: "Go straight to the moment",
              body: "Select a finding, return to the source, and decide what needs another pass.",
            },
          ].map(({ Icon, title, body }, i) => (
            <article className="step" key={title}>
              <div className="step-icon">
                <Icon size={22} strokeWidth={1.6} aria-hidden="true" />
              </div>
              <div>
                <span className="step-number">STEP 0{i + 1}</span>
                <h3>{title}</h3>
                <p>{body}</p>
              </div>
            </article>
          ))}
        </div>
      </section>
      <section className="trust-strip container">
        <ShieldCheck size={28} strokeWidth={1.5} aria-hidden="true" />
        <div>
          <h3>Your footage. Clear boundaries.</h3>
          <p>
            The default demo uses fixture data. Live model processing is
            separately configured and disclosed before upload.
          </p>
        </div>
        <Link className="text-link" href="/privacy">
          Privacy & control <ArrowUpRightIcon />
        </Link>
      </section>
      <section className="closing-section container">
        <p className="eyebrow">MAKE ROOM FOR THE NEXT GOOD TAKE</p>
        <h2>
          Your story deserves
          <br />a closer look.
        </h2>
        <StudioLink>Explore Fravli</StudioLink>
        <p>Early preview. Human judgment, always.</p>
      </section>
    </main>
  );
}
function ArrowUpRightIcon() {
  return <ArrowRight size={17} className="diagonal-arrow" aria-hidden="true" />;
}
