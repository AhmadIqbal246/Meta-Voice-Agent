import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    "Content-Type": "application/json",
  },
});

export function setAuthToken(token: string | null) {
  if (token) {
    api.defaults.headers.common.Authorization = `Token ${token}`;
    return;
  }
  delete api.defaults.headers.common.Authorization;
}

export function getErrorMessage(error: unknown, fallback = "Something went wrong.") {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail)) {
      return detail.join(" ");
    }
    if (detail && typeof detail === "object") {
      return Object.values(detail).flat().join(" ");
    }
    if (error.response?.data && typeof error.response.data === "object") {
      const values = Object.values(error.response.data as Record<string, unknown>).flat();
      const message = values
        .map((value) => (Array.isArray(value) ? value.join(" ") : String(value)))
        .join(" ");
      if (message.trim()) {
        return message;
      }
    }
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return fallback;
}
