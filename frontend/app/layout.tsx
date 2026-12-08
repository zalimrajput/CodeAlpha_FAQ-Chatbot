import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Askwise — Community FAQ Chatbot",
  description: "Get answers from a curated community FAQ collection."
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
