import type { Metadata } from "next";
import { IBM_Plex_Sans, Syne } from "next/font/google";

import { AppLayoutShell } from "@/components/Layout/AppLayoutShell";
import { AppProviders } from "@/components/Providers/AppProviders";

import "./globals.css";

const syne = Syne({
  subsets: ["latin"],
  variable: "--font-syne",
  weight: ["600", "700", "800"],
});

const ibmPlexSans = IBM_Plex_Sans({
  subsets: ["latin"],
  variable: "--font-ibm-plex-sans",
  weight: ["400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: "Signal Desk",
  description: "Facebook and WhatsApp Business discovery workspace",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      data-theme="light"
      className={`${syne.variable} ${ibmPlexSans.variable} h-full`}
    >
      <body className="min-h-full">
        <AppProviders>
          <AppLayoutShell>{children}</AppLayoutShell>
        </AppProviders>
      </body>
    </html>
  );
}
