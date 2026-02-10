import type { Metadata } from "next";
import "./globals.css";
import BottomNav from "@/components/BottomNav";

export const metadata: Metadata = {
  title: "enaDictionary",
  description: "Georgian Language Dictionary",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ka">
      <body className="antialiased">
        <main className="mx-auto max-w-lg min-h-screen">
          {children}
        </main>
        <BottomNav />
      </body>
    </html>
  );
}
