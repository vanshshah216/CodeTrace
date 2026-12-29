import type { NextConfig } from "next";

// Where the API is, for development and tests. In production Caddy stands in front of both and sends /api there. Only Caddy tells the
// API reliably who is calling: this forwarding would believe an address that the visitor made up, and the limits depend on it.
const api = process.env.API_URL ?? (process.env.NODE_ENV === "development" ? "http://127.0.0.1:8100" : "");

const config: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  reactStrictMode: true,
  rewrites: async () => (api ? [{ source: "/api/:path*", destination: `${api}/api/:path*` }] : []),
  experimental: { proxyTimeout: 150_000 }, // an upload may take two minutes
};

export default config;
