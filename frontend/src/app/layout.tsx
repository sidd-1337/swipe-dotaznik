import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Swipe Dotazník",
  description: "Swipe-based questionnaire application",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
