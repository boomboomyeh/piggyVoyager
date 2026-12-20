import { Container, getContainer } from "@cloudflare/containers";

const ALLOWED_STATIC_PATHS = new Set([
  "/",
  "/index.html",
  "/app.js",
  "/zip.js",
  "/style.css",
  "/manifest.webmanifest",
]);

declare global {
  namespace Cloudflare {
    interface Env {
      PIGGYVOYAGER: DurableObjectNamespace<PiggyVoyagerContainer>;
      R2_ACCOUNT_ID: string;
      R2_BUCKET_NAME: string;
      R2_ACCESS_KEY_ID: string;
      R2_SECRET_ACCESS_KEY: string;
      AUTH_PASSWORD: string;
      SESSION_SECRET_KEY: string;
      COOKIE_SECURE: string;
      GOOGLE_MAPS_API_KEY: string;
      GOOGLE_GEOCODING_API_KEY: string;
      TOTP_SECRET: string;
    }
  }
}

export class PiggyVoyagerContainer extends Container {
  defaultPort = 8080;
  sleepAfter = "10m";

  constructor(ctx: DurableObjectState<{}>, env: Cloudflare.Env) {
    super(ctx, env);
    this.envVars = {
      R2_ACCOUNT_ID: env.R2_ACCOUNT_ID,
      R2_BUCKET_NAME: env.R2_BUCKET_NAME,
      R2_ACCESS_KEY_ID: env.R2_ACCESS_KEY_ID,
      R2_SECRET_ACCESS_KEY: env.R2_SECRET_ACCESS_KEY,
      AUTH_PASSWORD: env.AUTH_PASSWORD,
      SESSION_SECRET_KEY: env.SESSION_SECRET_KEY,
      COOKIE_SECURE: env.COOKIE_SECURE,
      GOOGLE_MAPS_API_KEY: env.GOOGLE_MAPS_API_KEY,
      GOOGLE_GEOCODING_API_KEY: env.GOOGLE_GEOCODING_API_KEY,
      TOTP_SECRET: env.TOTP_SECRET,
    };
    console.log("PiggyVoyagerContainer env configured", {
      mapsKeyConfigured: Boolean(env.GOOGLE_MAPS_API_KEY),
      geocodingKeyConfigured: Boolean(env.GOOGLE_GEOCODING_API_KEY),
      totpConfigured: Boolean(env.TOTP_SECRET),
    });
  }
}

function isAllowedPath(pathname: string): boolean {
  return (
    ALLOWED_STATIC_PATHS.has(pathname) ||
    pathname.startsWith("/api/") ||
    pathname.startsWith("/icons/") ||
    pathname.startsWith("/fonts/") ||
    pathname.startsWith("/mascots/") ||
    pathname.startsWith("/moods/")
  );
}

function notFoundResponse(): Response {
  return new Response(
    JSON.stringify({ error: { code: "not_found", message: "资源不存在" } }),
    {
      status: 404,
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
      },
    },
  );
}

export default {
  async fetch(request: Request, env: Cloudflare.Env): Promise<Response> {
    const url = new URL(request.url);
    if (!isAllowedPath(url.pathname)) {
      return notFoundResponse();
    }
    const container = getContainer(env.PIGGYVOYAGER, "main");
    return container.fetch(request);
  },
};
