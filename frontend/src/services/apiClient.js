import axios from 'axios';
import { APP_CONFIG } from '../constants/config';
import { supabase } from './supabaseClient';

const apiClient = axios.create({
  baseURL: APP_CONFIG.apiBaseUrl,
  timeout: 60000,
});

apiClient.interceptors.request.use(async (config) => {
  if (supabase) {
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (session?.access_token) {
      config.headers.Authorization = `Bearer ${session.access_token}`;
    }
  }
  return config;
});

export default apiClient;
