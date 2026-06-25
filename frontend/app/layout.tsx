import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "VerifyAI — Claim Verification Platform",
  description:
    "AI-powered fact-checking platform. Extract and verify claims from YouTube videos, text, and documents with multi-source evidence analysis.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`dark ${inter.variable}`}>
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#0F172A" />
      </head>
      <body className="font-sans antialiased bg-background text-foreground overflow-hidden h-screen w-screen">
        {children}
      </body>
    </html>
  );
}
