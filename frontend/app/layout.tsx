import type { Metadata } from "next";
import "./globals.css";
import { Toaster } from "react-hot-toast";

export const metadata: Metadata = {
  title: "PTI Analytics",
  description: "Plataforma de análisis publicitario de PTI Consulting Partner",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>
        {children}
        <Toaster
          position="top-right"
          toastOptions={{
            duration: 4000,
            style: { fontFamily: "Inter, sans-serif", fontSize: "13px" },
            success: { iconTheme: { primary: "#2D7D46", secondary: "#fff" } },
            error: { iconTheme: { primary: "#C0392B", secondary: "#fff" } },
          }}
        />
      </body>
    </html>
  );
}
