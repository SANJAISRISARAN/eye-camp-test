import apiClient from './apiClient';
import { supabase } from './supabaseClient';

export const authService = {
  async signIn(email, password) {
    if (!supabase) {
      throw new Error(
        'Supabase is not configured. Copy frontend/.env.example to frontend/.env and set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.'
      );
    }
    const { data, error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) throw error;
    return data;
  },

  async signUp({ email, password, fullName }) {
    if (!supabase) {
      throw new Error(
        'Supabase is not configured. Copy frontend/.env.example to frontend/.env and set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.'
      );
    }
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: { data: { full_name: fullName } },
    });
    if (error) throw error;
    return data;
  },

  async signOut() {
    if (!supabase) return;
    const { error } = await supabase.auth.signOut();
    if (error) throw error;
  },

  async getMyProfile() {
    const { data } = await apiClient.get('/auth/me');
    return data;
  },

  async updateMyProfile(payload) {
    const { data } = await apiClient.patch('/auth/me', payload);
    return data;
  },
};
