// Turns API errors into one plain sentence for the UI.
import { ApiError } from "@/lib/http";

// FastAPI sends `detail` as a string for our own errors and as a list for validation
// errors ({loc, msg}[]). Show the first message either way.
export function errorMessage(error: unknown, fallback = "Something went wrong. Try again."): string {
  if (error instanceof ApiError) {
    const { detail, status } = error;
    if (typeof detail === "string" && detail) return detail;
    if (Array.isArray(detail) && detail[0]?.msg) {
      return String(detail[0].msg).replace(/^Value error, /, "");
    }
    if (status === 401) return "Your session ended. Sign in again.";
    if (status >= 500) return "The server had a problem. Check that the backend is running.";
    return fallback;
  }
  if (error instanceof TypeError) return "Can't reach the server. Check that the backend is running.";
  return fallback;
}
