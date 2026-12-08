// Sign-in shapes (backend: app/schemas/auth.py).

// Response of GET /auth/me, POST /auth/google and POST /auth/dev.
export type User = {
  id: string;
  email: string;
  name: string | null;
};

// Response of GET /auth/config: what the sign-in screen needs.
export type AuthConfig = {
  google_client_id: string | null; // public Google OAuth client id
  dev_login: boolean; // local demo sign-in is switched on
};
