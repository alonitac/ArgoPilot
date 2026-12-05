import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AgroPilot",
  description: "Daily irrigation plan for your plots",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full bg-white text-zinc-900">{children}</body>
    </html>
  );
}
