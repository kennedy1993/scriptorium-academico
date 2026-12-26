export type CitationStyle = "ABNT" | "APA" | "IEEE" | "VANCOUVER";

export interface UserProfile {
  id: string;
  institution: string | null;
  department: string | null;
  academic_degree: string | null;
  research_area: string | null;
  orcid: string | null;
  bio: string | null;
  preferred_citation_style: CitationStyle;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  last_login_at: string | null;
  created_at: string;
  profile: UserProfile | null;
}

export interface AuthResponse {
  user: User;
  token: {
    access_token: string;
    token_type: string;
    expires_in: number;
  };
}

export interface SessionItem {
  id: string;
  ip_address: string | null;
  user_agent: string | null;
  created_at: string;
  expires_at: string;
  is_current: boolean;
}

export interface HealthResponse {
  status: string;
  database: string;
  version: string;
}

export interface MessageResponse {
  message: string;
}

export interface ApiErrorPayload {
  error?: {
    code?: string;
    message?: string;
    details?: Array<{ field: string; message: string }> | null;
    request_id?: string | null;
  };
}
