import type { Metadata } from 'next';
import './globals.css';
import { PWAProvider } from './providers';

export const metadata: Metadata = {
  title: 'Golden Hour Grid - Emergency Response',
  description: 'Scan for emergency help - finds nearest trauma hospital and first aid',
  themeColor: '#0066CC',
  manifest: '/manifest.json',
  appleWebApp: {
    capable: true,
    statusBarStyle: 'default',
    title: 'Golden Hour Grid',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <link rel="manifest" href="/manifest.json" />
        <link rel="apple-touch-icon" href="/icon-192.png" />
        <meta name="theme-color" content="#0066CC" />
      </head>
      <body className="min-h-screen bg-background text-text antialiased">
        <PWAProvider>
          {children}
        </PWAProvider>
      </body>
    </html>
  );
}