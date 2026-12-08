import { ConvexHttpClient } from 'convex/browser';
import { ConvexReactClient } from 'convex/react';

const CONVEX_URL = import.meta.env.VITE_CONVEX_URL as string | undefined;

export const isConvexConfigured = Boolean(
  CONVEX_URL && CONVEX_URL.trim().length > 0,
);

export const convexReactClient = isConvexConfigured
  ? new ConvexReactClient(CONVEX_URL!)
  : null;

export const convexHttpClient = isConvexConfigured
  ? new ConvexHttpClient(CONVEX_URL!)
  : null;
