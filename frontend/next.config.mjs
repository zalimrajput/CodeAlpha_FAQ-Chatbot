/** @type {import('next').NextConfig} */
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

let _remoteHostname = "127.0.0.1";
let _remotePort = "8000";
let _remoteProtocol = "http";
try {
  const parsed = new URL(API_URL);
  _remoteHostname = parsed.hostname;
  _remotePort = parsed.port;
  _remoteProtocol = parsed.protocol.replace(":", "");
} catch {
  // fall back to defaults
}

const nextConfig = {
  reactStrictMode: true,
  images: {
    remotePatterns: [
      {
        protocol: _remoteProtocol,
        hostname: _remoteHostname,
        port: _remotePort,
        pathname: "/media/**",
      },
    ],
  },
};

export default nextConfig;
