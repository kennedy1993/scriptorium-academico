import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { queryClient } from "@/lib/queryClient";
import {
  refreshSessionRequest,
  registerAuthFailureHandler,
  setAccessToken,
} from "@/services/api";
import { authService } from "@/services/authService";
import type { AuthResponse, User } from "@/types/auth";

// Sinalizador nao-sensivel apenas para evitar chamadas /auth/refresh (401)
// quando o visitante ainda nao iniciou sessao. O token real fica somente em cookie HttpOnly.
const SESSION_HINT_KEY = "scriptorium_has_session";

function hasSessionHint(): boolean {
  try {
    return window.localStorage.getItem(SESSION_HINT_KEY) === "1";
  } catch {
    return false;
  }
}

function setSessionHint(active: boolean): void {
  try {
    if (active) {
      window.localStorage.setItem(SESSION_HINT_KEY, "1");
    } else {
      window.localStorage.removeItem(SESSION_HINT_KEY);
    }
  } catch {
    // ignora ambientes com storage restrito
  }
}

interface AuthContextValue {
  user: User | null;
  isAuthenticated: boolean;
  isInitializing: boolean;
  setSession: (auth: AuthResponse) => void;
  updateUser: (user: User) => void;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isInitializing, setIsInitializing] = useState(() => hasSessionHint());

  const clearLocalAuth = useCallback(() => {
    setSessionHint(false);
    setAccessToken(null);
    setUser(null);
    queryClient.clear();
  }, []);

  useEffect(() => {
    registerAuthFailureHandler(clearLocalAuth);
    if (!hasSessionHint()) {
      setIsInitializing(false);
      return;
    }

    let mounted = true;
    (async () => {
      const refreshed = await refreshSessionRequest();
      if (mounted) {
        if (refreshed) {
          setUser(refreshed.user);
        } else {
          setSessionHint(false);
        }
        setIsInitializing(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, [clearLocalAuth]);

  const setSession = useCallback((auth: AuthResponse) => {
    setSessionHint(true);
    setAccessToken(auth.token.access_token);
    setUser(auth.user);
  }, []);

  const updateUser = useCallback((updated: User) => {
    setUser(updated);
  }, []);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } catch {
      // mesmo em caso de sessao ja expirada, limpar estado local
    } finally {
      clearLocalAuth();
    }
  }, [clearLocalAuth]);

  const logoutAll = useCallback(async () => {
    try {
      await authService.logoutAll();
    } finally {
      clearLocalAuth();
    }
  }, [clearLocalAuth]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      isInitializing,
      setSession,
      updateUser,
      logout,
      logoutAll,
    }),
    [user, isInitializing, setSession, updateUser, logout, logoutAll]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth deve ser utilizado dentro de AuthProvider.");
  }
  return ctx;
}
