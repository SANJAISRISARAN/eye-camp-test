import { createContext, useCallback, useEffect, useState } from 'react';
import { supabase } from '../services/supabaseClient';
import { authService } from '../services/authService';

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [profileError, setProfileError] = useState(null);

  const loadProfile = useCallback(async () => {
    try {
      setProfileError(null);
      const data = await authService.getMyProfile();
      setProfile(data);
    } catch (err) {
      setProfile(null);
      setProfileError(err?.response?.data?.detail || err?.message || 'Unable to load profile.');
    }
  }, []);

  useEffect(() => {
    if (!supabase) {
      setLoading(false);
      return;
    }

    let mounted = true;
    supabase.auth.getSession().then(async ({ data: { session: initial } }) => {
      if (!mounted) return;
      setSession(initial);
      if (initial?.user) {
        await loadProfile();
      }
      if (mounted) setLoading(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async (_event, nextSession) => {
      setSession(nextSession);
      if (nextSession?.user) {
        await loadProfile();
      } else {
        setProfile(null);
      }
      setLoading(false);
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [loadProfile]);

  const signIn = async (email, password) => authService.signIn(email, password);
  const signUp = async (payload) => authService.signUp(payload);
  const signOut = async () => {
    await authService.signOut();
    setSession(null);
    setProfile(null);
  };

  const value = {
    session,
    user: session?.user || null,
    profile,
    role: profile?.role || 'doctor',
    isAuthenticated: Boolean(session?.user),
    isAdmin: profile?.role === 'admin',
    loading,
    profileError,
    refreshProfile: loadProfile,
    signIn,
    signUp,
    signOut,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
