import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import Alert from '../components/common/Alert';

export default function RoleRoute({ allowedRoles = [] }) {
  const { role, loading, profile } = useAuth();

  if (loading) return null;

  if (!profile) {
    return (
      <div className="mx-auto max-w-2xl p-8">
        <Alert variant="warning" title="Profile unavailable">
          Your clinician profile could not be loaded. Ensure the FastAPI backend and Supabase
          credentials are configured properly.
        </Alert>
      </div>
    );
  }

  if (!allowedRoles.includes(role)) {
    return <Navigate to="/dashboard" replace />;
  }

  return <Outlet />;
}
