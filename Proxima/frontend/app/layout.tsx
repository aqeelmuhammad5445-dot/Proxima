import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Brightpath — Your learning space",
  description: "A calmer way to learn, built around your BIEK subjects.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
