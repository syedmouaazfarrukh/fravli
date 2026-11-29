import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Fravli Studio · Every frame tells a story',
  description: 'Review your video and inspect the moments worth another look.',
  robots: { index: false, follow: false },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
