import type { Metadata } from 'next';
import { Inter, Instrument_Serif, JetBrains_Mono } from 'next/font/google';
import './globals.css';

const sans = Inter({
  subsets: ['latin'],
  variable: '--font-sans',
  display: 'swap',
});

const display = Instrument_Serif({
  subsets: ['latin'],
  weight: '400',
  style: ['normal', 'italic'],
  variable: '--font-display',
  display: 'swap',
});

const mono = JetBrains_Mono({
  subsets: ['latin'],
  variable: '--font-mono',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'SourceChain — We autopsy the internet.',
  description:
    'Trace any claim back to its original source. SourceChain builds the provenance chain and measures how much meaning mutated at every hop.',
  openGraph: {
    title: 'SourceChain — We autopsy the internet.',
    description:
      'Trace any claim back to its original source. SourceChain builds the provenance chain and measures how much meaning mutated at every hop.',
    type: 'website',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${sans.variable} ${display.variable} ${mono.variable}`}
    >
      <body className="bg-void text-ink grain">{children}</body>
    </html>
  );
}
