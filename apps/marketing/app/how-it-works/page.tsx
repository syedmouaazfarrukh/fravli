import type { Metadata } from "next";
import { ArrowRight, Film, Frame, ScanEye, ListChecks } from "lucide-react";
import { StudioLink } from "../../components/site-shell";
export const metadata: Metadata = { title: "How it works" };
const steps = [
  {
    Icon: Film,
    title: "Start with the footage",
    text: "Upload your video through the studio. Fravli validates the file and prepares source-aligned frames so findings can lead back to the right moment.",
  },
  {
    Icon: Frame,
    title: "Look across the cut",
    text: "A live review profile compares evidence for character changes, continuity breaks and visual defects. The selected profile determines which checks can run.",
  },
  {
    Icon: ScanEye,
    title: "Make the finding inspectable",
    text: "Notes include a category, source time, severity and a concise explanation. Click a finding to seek the video and compare the evidence yourself.",
  },
  {
    Icon: ListChecks,
    title: "Keep the limits in view",
    text: "Coverage is part of the result. An incomplete check is marked as incomplete; no findings does not mean a perfect video. The initial preview does not assess lip-sync.",
  },
];
export default function HowItWorks() {
  return (
    <main id="main" className="document-page container">
      <div className="document-intro">
        <p className="eyebrow">A WORKFLOW, NOT A VERDICT</p>
        <h1>
          From a passing glance
          <br />
          to a closer look.
        </h1>
        <p>
          Fravli brings the video and the review together. You stay in charge of
          what happens next.
        </p>
      </div>
      <div className="detail-grid">
        {steps.map(({ Icon, title, text }, i) => (
          <article className="detail-card" key={title}>
            <div className="detail-index">
              <Icon size={26} strokeWidth={1.6} aria-hidden="true" />
              <span>0{i + 1}</span>
            </div>
            <h2>{title}</h2>
            <p>{text}</p>
          </article>
        ))}
      </div>
      <aside className="explain-panel">
        <p className="eyebrow">WHAT EARLY PREVIEW MEANS</p>
        <h2>
          Explore the experience.
          <br />
          Know what is running.
        </h2>
        <p>
          The default fixture profile demonstrates the review flow with
          deterministic example data. It does not analyze your video with AI,
          and its notes are not measured findings. The studio labels this mode
          throughout the review.
        </p>
        <p>
          A live AI profile requires a configured provider and budget. Its
          actual coverage and processing destination are shown in the studio.
          Accuracy has not yet been benchmarked against strategist notes; the
          examples required for that evaluation are still pending.
        </p>
        <p>
          Automatic editing, accounts and creator coaching are planned later.
          The preview focuses on upload, review and inspection.
        </p>
        <StudioLink>Open studio</StudioLink>
      </aside>
      <a
        className="text-link"
        href="https://github.com/syedmouaazfarrukh/fravli"
      >
        Explore the architecture on GitHub{" "}
        <ArrowRight size={17} aria-hidden="true" />
      </a>
    </main>
  );
}
