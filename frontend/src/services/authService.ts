import { apiRequest } from "@/services/api";
import type {
  AuthResponse,
  HealthResponse,
  MessageResponse,
  SessionItem,
  User,
} from "@/types/auth";

export const authService = {
  register(payload: {
    full_name: string;
    email: string;
    password: string;
    institution?: string;
    academic_degree?: string;
  }) {
    return apiRequest<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthRefresh: true,
    });
  },

  login(payload: { email: string; password: string }) {
    return apiRequest<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthRefresh: true,
    });
  },

  logout() {
    return apiRequest<MessageResponse>("/auth/logout", {
      method: "POST",
      skipAuthRefresh: true,
    });
  },

  logoutAll() {
    return apiRequest<MessageResponse>("/auth/logout-all", {
      method: "POST",
    });
  },

  forgotPassword(email: string) {
    return apiRequest<MessageResponse>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
      skipAuthRefresh: true,
    });
  },

  resetPassword(payload: { token: string; new_password: string }) {
    return apiRequest<MessageResponse>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthRefresh: true,
    });
  },

  listSessions() {
    return apiRequest<SessionItem[]>("/auth/sessions", { method: "GET" });
  },

  revokeSession(sessionId: string) {
    return apiRequest<MessageResponse>(`/auth/sessions/${sessionId}`, {
      method: "DELETE",
    });
  },

  getMe() {
    return apiRequest<User>("/users/me", { method: "GET" });
  },

  updateMe(payload: {
    full_name?: string;
    profile?: {
      institution?: string;
      department?: string;
      academic_degree?: string;
      research_area?: string;
      orcid?: string;
      bio?: string;
      preferred_citation_style?: "ABNT" | "APA" | "IEEE" | "VANCOUVER";
    };
  }) {
    return apiRequest<User>("/users/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  changePassword(payload: { current_password: string; new_password: string }) {
    return apiRequest<MessageResponse>("/users/me/change-password", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  health() {
    return apiRequest<HealthResponse>("/health", {
      method: "GET",
      skipAuthRefresh: true,
    });
  },
};
