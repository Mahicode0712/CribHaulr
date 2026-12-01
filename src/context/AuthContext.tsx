"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";
import {
  clearRecordedGuestTokens,
  getRecordedGuestTokens,
  loadStoredSession,
  supabaseAuth,
  type SupabaseSession,
} from "@/lib/supabase";
import type { ProfileRead } from "@/types/api.generated";

const ADMIN_ROLES = new Set(["admin", "staff", "manager", "owner"]);

interface AuthContextValue {
  session: SupabaseSession | null;
  profile: ProfileRead | null;
  loading: boolean;
  isAuthenticated: boolean;
  isAdmin: boolean;
  signIn: (email: string, password: string) => Promise<ProfileRead | null>;
  signUp: (params: {
    email: string;
    password: string;
    name?: string;
    phone?: string;
    college?: string;
    referralCode?: string;
  }) => Promise<{ needsEmailConfirmation: boolean; profile: ProfileRead | null }>;
  signOut: () => Promise<void>;
  refreshProfile: () => Promise<ProfileRead | null>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<SupabaseSession | null>(null);
  const [profile, setProfile] = useState<ProfileRead | null>(null);
  const [loading, setLoading] = useState(true);

  const syncProfileAndClaim = useCallback(async (activeSession: SupabaseSession | null) => {
    if (!activeSession) {
      setProfile(null);
      return null;
    }
    try {
      const me = await api.account.getMe();
      setProfile(me);
      const guestTokens = getRecordedGuestTokens();
      if (guestTokens.length > 0) {
        await api.account.claimGuestData(guestTokens).catch(() => null);
        clearRecordedGuestTokens();
      }
      return me;
    } catch {
      setProfile(null);
      return null;
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    const init = async () => {
      const stored = loadStoredSession();
      if (!stored) {
        if (mounted) setLoading(false);
        return;
      }
      const token = await supabaseAuth.getValidAccessToken();
      const freshSession = token ? loadStoredSession() : null;
      if (mounted) {
        setSession(freshSession);
        await syncProfileAndClaim(freshSession);
        setLoading(false);
      }
    };
    void init();
    return () => {
      mounted = false;
    };
  }, [syncProfileAndClaim]);

  const signIn = useCallback(
    async (email: string, password: string): Promise<ProfileRead | null> => {
      const nextSession = await supabaseAuth.signInWithPassword(email, password);
      setSession(nextSession);
      return syncProfileAndClaim(nextSession);
    },
    [syncProfileAndClaim]
  );

  const signUp = useCallback(
    async (params: {
      email: string;
      password: string;
      name?: string;
      phone?: string;
      college?: string;
      referralCode?: string;
    }): Promise<{ needsEmailConfirmation: boolean; profile: ProfileRead | null }> => {
      const res = await supabaseAuth.signUp(params);
      if (!res.session) {
        return { needsEmailConfirmation: true, profile: null };
      }
      setSession(res.session);
      if (params.name || params.phone || params.college) {
        await api.account
          .updateMe({
            name: params.name,
            phone: params.phone,
            college: params.college,
          })
          .catch(() => null);
      }
      if (params.referralCode?.trim()) {
        await api.account.applyReferral(params.referralCode.trim()).catch(() => null);
      }
      const me = await syncProfileAndClaim(res.session);
      return { needsEmailConfirmation: false, profile: me };
    },
    [syncProfileAndClaim]
  );

  const signOut = useCallback(async () => {
    await supabaseAuth.signOut(session?.access_token);
    setSession(null);
    setProfile(null);
  }, [session?.access_token]);

  const refreshProfile = useCallback(async () => {
    return syncProfileAndClaim(loadStoredSession());
  }, [syncProfileAndClaim]);

  const isAuthenticated = Boolean(session?.access_token);
  const isAdmin = Boolean(profile?.role && ADMIN_ROLES.has(profile.role));

  return (
    <AuthContext.Provider
      value={{
        session,
        profile,
        loading,
        isAuthenticated,
        isAdmin,
        signIn,
        signUp,
        signOut,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside <AuthProvider>");
  }
  return ctx;
}
