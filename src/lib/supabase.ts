export interface SupabaseUser {
  id: string;
  email?: string;
  user_metadata?: Record<string, unknown>;
}

export interface SupabaseSession {
  access_token: string;
  refresh_token: string;
  expires_at: number; // unix seconds
  user: SupabaseUser;
}

const SESSION_KEY = "cribhaulr-auth-session";
const GUEST_TOKENS_KEY = "cribhaulr-guest-tokens";

function getSupabaseConfig(): { url: string; key: string } | null {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL?.replace(/\/+$/, "");
  const key =
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY ||
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !key || url.includes("your-project")) {
    return null;
  }
  return { url, key };
}

export function isSupabaseConfigured(): boolean {
  return getSupabaseConfig() !== null;
}

export function loadStoredSession(): SupabaseSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as SupabaseSession;
    if (!parsed?.access_token || !parsed?.user?.id) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function saveStoredSession(session: SupabaseSession | null): void {
  if (typeof window === "undefined") return;
  try {
    if (session === null) {
      localStorage.removeItem(SESSION_KEY);
    } else {
      localStorage.setItem(SESSION_KEY, JSON.stringify(session));
    }
  } catch {
    // ignore storage errors
  }
}

export function recordGuestToken(token: string): void {
  if (typeof window === "undefined" || !token) return;
  try {
    const existing = getRecordedGuestTokens();
    if (!existing.includes(token)) {
      localStorage.setItem(GUEST_TOKENS_KEY, JSON.stringify([...existing, token].slice(-20)));
    }
  } catch {
    // ignore
  }
}

export function getRecordedGuestTokens(): string[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(GUEST_TOKENS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((t) => typeof t === "string") : [];
  } catch {
    return [];
  }
}

export function clearRecordedGuestTokens(): void {
  if (typeof window === "undefined") return;
  try {
    localStorage.removeItem(GUEST_TOKENS_KEY);
  } catch {
    // ignore
  }
}

function normalizeAuthSession(data: Record<string, unknown>): SupabaseSession {
  const accessToken = String(data.access_token || "");
  const refreshToken = String(data.refresh_token || "");
  const expiresIn = Number(data.expires_in || 3600);
  const expiresAt = Number(data.expires_at || Math.floor(Date.now() / 1000) + expiresIn);
  const user = (data.user || {}) as SupabaseUser;
  return {
    access_token: accessToken,
    refresh_token: refreshToken,
    expires_at: expiresAt,
    user,
  };
}

async function authFetch(path: string, init: RequestInit): Promise<Record<string, unknown>> {
  const cfg = getSupabaseConfig();
  if (!cfg) {
    throw new Error(
      "Supabase Auth is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY."
    );
  }
  const res = await fetch(`${cfg.url}/auth/v1${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      apikey: cfg.key,
      ...(init.headers || {}),
    },
  });
  const body = (await res.json().catch(() => ({}))) as Record<string, unknown>;
  if (!res.ok) {
    const msg =
      (typeof body.error_description === "string" && body.error_description) ||
      (typeof body.msg === "string" && body.msg) ||
      (typeof body.message === "string" && body.message) ||
      "Authentication request failed";
    throw new Error(msg);
  }
  return body;
}

export const supabaseAuth = {
  async signInWithPassword(email: string, password: string): Promise<SupabaseSession> {
    const data = await authFetch("/token?grant_type=password", {
      method: "POST",
      body: JSON.stringify({ email: email.trim(), password }),
    });
    const session = normalizeAuthSession(data);
    saveStoredSession(session);
    return session;
  },

  async signUp(params: {
    email: string;
    password: string;
    name?: string;
    phone?: string;
    college?: string;
  }): Promise<{ session: SupabaseSession | null; needsEmailConfirmation: boolean }> {
    const data = await authFetch("/signup", {
      method: "POST",
      body: JSON.stringify({
        email: params.email.trim(),
        password: params.password,
        data: {
          name: params.name?.trim(),
          phone: params.phone?.trim(),
          college: params.college?.trim(),
        },
      }),
    });
    if (typeof data.access_token === "string" && data.access_token) {
      const session = normalizeAuthSession(data);
      saveStoredSession(session);
      return { session, needsEmailConfirmation: false };
    }
    return { session: null, needsEmailConfirmation: true };
  },

  async refreshSession(refreshToken: string): Promise<SupabaseSession | null> {
    try {
      const data = await authFetch("/token?grant_type=refresh_token", {
        method: "POST",
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      const session = normalizeAuthSession(data);
      saveStoredSession(session);
      return session;
    } catch {
      saveStoredSession(null);
      return null;
    }
  },

  async signOut(accessToken?: string): Promise<void> {
    if (accessToken && getSupabaseConfig()) {
      try {
        await authFetch("/logout", {
          method: "POST",
          headers: { Authorization: `Bearer ${accessToken}` },
        });
      } catch {
        // ignore remote logout errors
      }
    }
    saveStoredSession(null);
  },

  async getValidAccessToken(): Promise<string | null> {
    const current = loadStoredSession();
    if (!current) return null;
    const now = Math.floor(Date.now() / 1000);
    if (current.expires_at - now > 60) {
      return current.access_token;
    }
    const refreshed = await this.refreshSession(current.refresh_token);
    return refreshed?.access_token ?? null;
  },
};
