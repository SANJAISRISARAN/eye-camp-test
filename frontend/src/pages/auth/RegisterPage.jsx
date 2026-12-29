import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { APP_CONFIG } from '../../constants/config';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import logo from '../../assets/logo.png';

export default function RegisterPage() {
  const { signUp } = useAuth();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSuccess(false);
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    setLoading(true);
    try {
      await signUp({ email: email.trim(), password, fullName: fullName.trim() });
      setSuccess(true);
    } catch (err) {
      setError(err?.message || 'Unable to register account.');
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
            Create clinician account
          </h1>
          <p className="mt-0.5 text-xs text-[#64748B]">
            New accounts default to the doctor role.
          </p>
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
          {success && (
            <Alert variant="success" title="Account created" className="mb-4">
              Check your email to confirm your address, then sign in.
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            <div>
              <label className="clinical-label" htmlFor="full_name">
                Full Name
              </label>
              <input
                id="full_name"
                className="clinical-input"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Dr. Full Name"
                required
              />
            </div>
            <div>
              <label className="clinical-label" htmlFor="reg_email">
                Work Email
              </label>
              <input
                id="reg_email"
                type="email"
                autoComplete="email"
                className="clinical-input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="clinical-label" htmlFor="reg_password">
                Password (min. 8 characters)
              </label>
              <input
                id="reg_password"
                type="password"
                autoComplete="new-password"
                className="clinical-input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <Button type="submit" loading={loading} className="w-full" size="md">
              Create account
            </Button>
          </form>

          <p className="mt-4 text-center text-xs text-[#64748B]">
            Already have an account?{' '}
            <Link to="/login" className="font-medium text-[#2563EB] hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
