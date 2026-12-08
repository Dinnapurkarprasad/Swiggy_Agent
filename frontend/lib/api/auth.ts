// Pure API calls for host sign-in (backend: app/api/auth.py). No React here.
import { request } from "@/lib/http";
import type { AuthConfig, User } from "@/lib/types/auth";

// GET /auth/config: Google client id and whether the local demo sign-in is on.
export function getAuthConfig(): Promise<AuthConfig> {
  return request<AuthConfig>("/auth/config");
}

// GET /auth/me: the signed-in host. 401 = not signed in.
export function getMe(): Promise<User> {
  return request<User>("/auth/me");
}

// POST /auth/google: exchange Google's ID token for our httpOnly login cookie.
export function loginWithGoogle(credential: string): Promise<User> {
  return request<User>("/auth/google", { method: "POST", body: JSON.stringify({ credential }) });
}

// POST /auth/dev: local demo sign-in (only when DEV_LOGIN_ENABLED on the backend).
export function loginAsDemoHost(): Promise<User> {
  return request<User>("/auth/dev", { method: "POST", body: JSON.stringify({}) });
}

// POST /auth/logout: clear the login cookie.
export function logout(): Promise<void> {
  return request<void>("/auth/logout", { method: "POST" });
}
