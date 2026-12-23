import type { Metadata } from "next";
import { Bebas_Neue, Oswald } from "next/font/google";
import { GhostPanel } from "@/components/GhostPanel";
import { SiteHeader } from "@/components/SiteHeader";
import "./globals.css";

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
    "Two-player Marvel draft auction. Bid from $100, assemble a roster, and win on average power.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${bebas.variable} ${oswald.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <SiteHeader />
        {children}
        <GhostPanel />
      </body>
    </html>
  );
}
