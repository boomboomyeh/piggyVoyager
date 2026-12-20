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

const ENV_FINGERPRINT_KEY = "container-env-fingerprint";

function containerEnvVars(env: Cloudflare.Env): Record<string, string> {
  return {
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
}

async function sha256Hex(value: string): Promise<string> {
  const encoded = new TextEncoder().encode(value);
  const digest = await crypto.subtle.digest("SHA-256", encoded);
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

async function envFingerprint(envVars: Record<string, string>): Promise<string> {
  const entries = Object.entries(envVars).sort(([left], [right]) => left.localeCompare(right));
  return await sha256Hex(JSON.stringify(entries));
}

export class PiggyVoyagerContainer extends Container {
  defaultPort = 8080;
  sleepAfter = "10m";

  private envFingerprintValue: string | null = null;

  constructor(ctx: DurableObjectState<{}>, env: Cloudflare.Env) {
    super(ctx, env);
    this.envVars = containerEnvVars(env);
    console.log("PiggyVoyagerContainer env configured", {
      mapsKeyConfigured: Boolean(env.GOOGLE_MAPS_API_KEY),
      geocodingKeyConfigured: Boolean(env.GOOGLE_GEOCODING_API_KEY),
      totpConfigured: Boolean(env.TOTP_SECRET),
    });
  }

  async syncEnvironment(
    envVars: Record<string, string>,
    fingerprint: string,
  ): Promise<void> {
    this.envVars = envVars;
    if (this.envFingerprintValue === fingerprint) {
      return;
    }
    const stored = await this.ctx.storage.get<string>(ENV_FINGERPRINT_KEY);
    if (stored !== fingerprint) {
      if (this.ctx.container?.running) {
        console.log("PiggyVoyagerContainer env changed; restarting container");
        await this.destroy();
      }
      await this.ctx.storage.put(ENV_FINGERPRINT_KEY, fingerprint);
    }
    this.envFingerprintValue = fingerprint;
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
    const envVars = containerEnvVars(env);
    const fingerprint = await envFingerprint(envVars);
    try {
      await container.syncEnvironment(envVars, fingerprint);
    } catch (error) {
      console.error("Failed to sync container environment", error);
    }
    return container.fetch(request);
  },
};
