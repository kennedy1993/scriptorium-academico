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
  const [isInitializing, setIsInitializing] = useState(true);

  const clearLocalAuth = useCallback(() => {
    setAccessToken(null);
    setUser(null);
    queryClient.clear();
  }, []);

  useEffect(() => {
    registerAuthFailureHandler(clearLocalAuth);
    let mounted = true;
    (async () => {
      const refreshed = await refreshSessionRequest();
      if (mounted && refreshed) {
        setUser(refreshed.user);
      }
      if (mounted) {
        setIsInitializing(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, [clearLocalAuth]);

  const setSession = useCallback((auth: AuthResponse) => {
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
