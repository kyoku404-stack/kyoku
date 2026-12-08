import React from 'react';
import { ConvexProvider } from 'convex/react';
import { ThemeProvider } from '@/context/ThemeContext';
import { convexReactClient } from '@/services/convexClient';

interface ProvidersProps {
  children: React.ReactNode;
}

export const Providers: React.FC<ProvidersProps> = ({ children }) => {
  const content = <ThemeProvider defaultTheme="system">{children}</ThemeProvider>;

  if (convexReactClient) {
    return <ConvexProvider client={convexReactClient}>{content}</ConvexProvider>;
  }

  return content;
};
