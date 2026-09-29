import { Container, getContainer } from "@cloudflare/containers";
import { env } from "cloudflare:workers";

export class PiggyVoyagerContainer extends Container {
  defaultPort = 8080;
  sleepAfter = "10m";
  envVars = {
    R2_ACCOUNT_ID: env.R2_ACCOUNT_ID,
    R2_BUCKET_NAME: env.R2_BUCKET_NAME,
    R2_ACCESS_KEY_ID: env.R2_ACCESS_KEY_ID,
    R2_SECRET_ACCESS_KEY: env.R2_SECRET_ACCESS_KEY,
    AUTH_PASSWORD: env.AUTH_PASSWORD,
    SESSION_SECRET_KEY: env.SESSION_SECRET_KEY,
    COOKIE_SECURE: env.COOKIE_SECURE,
  };
}

interface Env {
  PIGGYVOYAGER: DurableObjectNamespace<PiggyVoyagerContainer>;
  R2_ACCOUNT_ID: string;
  R2_BUCKET_NAME: string;
  R2_ACCESS_KEY_ID: string;
  R2_SECRET_ACCESS_KEY: string;
  AUTH_PASSWORD: string;
  SESSION_SECRET_KEY: string;
  COOKIE_SECURE: string;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const container = getContainer(env.PIGGYVOYAGER, "main");
    return container.fetch(request);
  },
};
