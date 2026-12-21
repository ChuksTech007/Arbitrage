import type { Metadata } from "next";
import "./globals.css";
import { Shell } from "@/components/Shell";

// Fonts are self-hosted from /public/fonts (Inter, IBM Plex Mono — SIL Open Font Licence)
// so the UI renders the same offline, on slow connections, and on any host.

export const metadata: Metadata = {
  title: "Odds Intelligence",
  description: "Nigerian football odds intelligence — simulated demo until a licensed provider is connected.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="dark">
      <head>
        <link rel="preload" href="/fonts/Inter-Variable-latin.woff2" as="font" type="font/woff2" crossOrigin="anonymous" />
      </head>
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
