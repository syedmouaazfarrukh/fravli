import type { Metadata } from "next";
import { Header, Footer } from "../components/site-shell";
import "./globals.css";
export const metadata: Metadata = {
  title: {
    default: "Fravli — Catch the break in the story",
    template: "%s · Fravli",
  },
  description:
    "A calmer video review workflow. Upload your video, inspect timecoded findings, and return to the moments worth another look.",
  icons: { icon: "/fravli-mark.svg" },
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main">
          Skip to content
        </a>
        <Header />
        {children}
        <Footer />
      </body>
    </html>
  );
}
