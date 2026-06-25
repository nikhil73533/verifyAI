import type { Metadata } from "next";
import "./globals.css";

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
    <html lang="en">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#0a0a0f" />
      </head>
      <body>{children}</body>
    </html>
  );
}
