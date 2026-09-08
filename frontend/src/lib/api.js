import axios from "axios";

export const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

export const api = axios.create({ baseURL: API, withCredentials: true });

export function apiMessage(error, fallback = "Something went wrong. Please try again.") {
  const detail = error?.response?.data?.detail;
  if (!detail) return error?.message === "Network Error" ? "Cannot reach Alexander. Please try again." : fallback;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((e) => (typeof e?.msg === "string" ? e.msg : "")).filter(Boolean).join(" ") || fallback;
  }
  if (typeof detail.message === "string") return detail.message;
  if (typeof detail.msg === "string") return detail.msg;
  return fallback;
}

export function apiCode(error) {
  const detail = error?.response?.data?.detail;
  return detail && typeof detail === "object" ? detail.code : null;
}

export function resolveMedia(url) {
  if (!url) return null;
  return url.startsWith("/api/") ? `${BACKEND_URL}${url}` : url;
}
