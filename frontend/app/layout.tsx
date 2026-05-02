import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Market Signal Scanner",
  description: "Personal-use anomaly scanner for unusual market activity.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
