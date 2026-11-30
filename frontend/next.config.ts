import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  // Kept off on purpose: plain dynamic rendering is simpler for a one-week project.
  cacheComponents: false,
  images: {
    remotePatterns: [{ protocol: "http", hostname: "**", pathname: "/media/**" }],
    unoptimized: true,
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
