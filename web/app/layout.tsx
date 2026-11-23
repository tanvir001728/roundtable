import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Roundtable",
  description: "Where a leadership team runs its week",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
