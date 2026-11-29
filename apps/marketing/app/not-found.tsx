import Link from "next/link";
export default function NotFound() {
  return (
    <main id="main" className="document-page container">
      <p className="eyebrow">404 · OUT OF FRAME</p>
      <h1>This page isn’t in the cut.</h1>
      <p>Let’s return to the beginning.</p>
      <Link className="button" href="/">
        Back to Fravli
      </Link>
    </main>
  );
}
