import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { APP_CONFIG } from '../../constants/config';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import logo from '../../assets/logo.png';

export default function LoginPage() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const from = location.state?.from?.pathname || '/dashboard';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await signIn(email.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(err?.message || 'Unable to sign in. Check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#F8FAFC] px-4 py-12">
      <div className="w-full max-w-sm">
        <div className="mb-6 flex flex-col items-center text-center">
          <img src={logo} alt="RetinaScreen AI" className="mb-3 h-10 w-10 rounded-lg" />
          <h1 className="text-lg font-semibold tracking-tight text-[#172554]">
            {APP_CONFIG.appName}
          </h1>
          <p className="mt-0.5 text-xs text-[#64748B]">Sign in to your clinical workspace</p>
        </div>

        <div className="clinical-card p-6">
          {!APP_CONFIG.isSupabaseConfigured && (
            <Alert variant="warning" title="Supabase not configured" className="mb-4">
              Set <code>VITE_SUPABASE_URL</code> and <code>VITE_SUPABASE_ANON_KEY</code> in{' '}
              <code>frontend/.env</code>.
            </Alert>
          )}
          {error && (
            <Alert variant="error" className="mb-4">
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            <div>
              <label className="clinical-label" htmlFor="email">
                Email
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                className="clinical-input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div>
              <label className="clinical-label" htmlFor="password">
                Password
              </label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                className="clinical-input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <Button type="submit" loading={loading} className="w-full" size="md">
              Sign in
            </Button>
          </form>

          <p className="mt-4 text-center text-xs text-[#64748B]">
            New clinician?{' '}
            <Link to="/register" className="font-medium text-[#2563EB] hover:underline">
              Create account
            </Link>
          </p>
        </div>

        <p className="mt-5 text-center text-[11px] leading-relaxed text-[#94A3B8]">
          Screening support only. Does not replace ophthalmologist diagnosis.
        </p>
      </div>
    </div>
  );
}
