import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";
import { DisclaimerBar, DisclaimerGate } from "@/components/Disclaimer";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "BrainBuilder — Natural Nootropic Superstack Engine",
  description: "Cheminformatics + molecular docking + safety-bounded superstack discovery for natural cognitive enhancers.",
};

const NAV = [
  { href: "/", label: "Overview" },
  { href: "/compounds", label: "Compounds" },
  { href: "/docking", label: "Docking" },
  { href: "/synergy", label: "Synergy" },
  { href: "/superstack", label: "Superstacks" },
];

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} antialiased`}>
      <body>
        <DisclaimerBar />
        <header style={{ position: "sticky", top: 0, zIndex: 40, backdropFilter: "blur(12px)", background: "rgba(6,7,13,0.7)", borderBottom: "1px solid var(--border)" }}>
          <div style={{ maxWidth: 1180, margin: "0 auto", padding: "12px 20px", display: "flex", alignItems: "center", gap: 24 }}>
            <Link href="/" style={{ display: "flex", alignItems: "center", gap: 10, textDecoration: "none", color: "var(--text)" }}>
              <span style={{ fontSize: 22 }}>🧠</span>
              <span style={{ fontWeight: 800, fontSize: 18, letterSpacing: -0.3 }}>
                Brain<span className="gradient-text">Builder</span>
              </span>
            </Link>
            <nav style={{ display: "flex", gap: 6, marginLeft: "auto" }}>
              {NAV.map((n) => (
                <Link key={n.href} href={n.href} style={{ padding: "7px 13px", borderRadius: 9, fontSize: 14, fontWeight: 600, color: "var(--muted)", textDecoration: "none" }} className="card-hover">
                  {n.label}
                </Link>
              ))}
            </nav>
          </div>
        </header>
        <main style={{ maxWidth: 1180, margin: "0 auto", padding: "28px 20px 80px" }}>{children}</main>
        <DisclaimerGate />
      </body>
    </html>
  );
}
