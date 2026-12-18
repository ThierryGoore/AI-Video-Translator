const API_ORIGIN = process.env.API_ORIGIN || "http://localhost:8000";

/** @type {import('next').NextConfig} */
export default {
  output: "standalone",
  skipTrailingSlashRedirect: true, // Django routes end with "/": never redirect them away
  // Same-origin proxy: httpOnly auth cookies work without CORS and stay SameSite=Lax.
  async rewrites() {
    return [
      // The first rule keeps the trailing slash that Django's routes require.
      { source: "/api/:path*/", destination: `${API_ORIGIN}/api/:path*/` },
      { source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` },
    ];
  },
};
