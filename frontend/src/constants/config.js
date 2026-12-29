export const APP_CONFIG = {
  appName: 'RetinaScreen AI',
  tagline: 'Clinical Diabetic Retinopathy Screening',
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
  supabaseUrl: import.meta.env.VITE_SUPABASE_URL || '',
  supabaseAnonKey: import.meta.env.VITE_SUPABASE_ANON_KEY || '',
  isSupabaseConfigured: Boolean(
    import.meta.env.VITE_SUPABASE_URL && import.meta.env.VITE_SUPABASE_ANON_KEY
  ),
  maxUploadSizeMb: 10,
  acceptedImageTypes: 'image/jpeg,image/png,image/bmp,image/tiff,image/webp',
  disclaimer:
    'AI predictions are intended solely as diabetic retinopathy screening support and are not confirmed medical diagnoses. All findings require review by a qualified ophthalmologist.',
};
