import { createClient } from '@supabase/supabase-js';
import { APP_CONFIG } from '../constants/config';

// Uses ONLY the public anon key. Service-role keys are strictly backend-only.
export const supabase = APP_CONFIG.isSupabaseConfigured
  ? createClient(APP_CONFIG.supabaseUrl, APP_CONFIG.supabaseAnonKey, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        detectSessionInUrl: true,
      },
    })
  : null;
