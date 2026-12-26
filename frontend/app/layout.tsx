import type { Metadata } from "next";
import { Suspense } from "react";
import { Bebas_Neue, Oswald } from "next/font/google";
import { GoogleTagManager } from "@next/third-parties/google";
import { GhostPanel } from "@/components/GhostPanel";
import { HallWatch } from "@/components/HallWatch";
import { SiteHeader } from "@/components/SiteHeader";
import { UsernameGate } from "@/components/UsernameGate";
import "./globals.css";

const gtmId =
  process.env.NEXT_PUBLIC_GTM_ID?.trim() || "GTM-P33CJXHH";

const bebas = Bebas_Neue({
  weight: "400",
  subsets: ["latin"],
  variable: "--font-bebas",
});

const oswald = Oswald({
  subsets: ["latin"],
  variable: "--font-oswald",
});

export const metadata: Metadata = {
  title: "Marvel Power Auction",
  description:
    "Two-player Marvel draft auction. Bid from $100, assemble a roster, then battle with power as health.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${bebas.variable} ${oswald.variable} h-full antialiased`}>
      {gtmId ? <GoogleTagManager gtmId={gtmId} /> : null}
      <body className="min-h-full flex flex-col">
        {gtmId ? (
          <noscript>
            <iframe
              src={`https://www.googletagmanager.com/ns.html?id=${gtmId}`}
              height="0"
              width="0"
              style={{ display: "none", visibility: "hidden" }}
              title="Google Tag Manager"
            />
          </noscript>
        ) : null}
        <Suspense fallback={<header className="site-header" />}>
          <SiteHeader />
        </Suspense>
        {children}
        <UsernameGate />
        <HallWatch />
        <GhostPanel />
      </body>
    </html>
  );
}
