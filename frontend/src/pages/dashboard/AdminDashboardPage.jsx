import { useCallback, useEffect, useState } from 'react';
import { Activity, FileText, ShieldCheck, Users } from 'lucide-react';
import StatCard from '../../components/common/StatCard';
import Card from '../../components/common/Card';
import Badge, { DRGradeBadge } from '../../components/common/Badge';
import Alert from '../../components/common/Alert';
import Spinner from '../../components/common/Spinner';
import SeverityDistributionChart from '../../components/dashboard/SeverityDistributionChart';
import { adminService } from '../../services/adminService';
import { extractApiError } from '../../utils/validators';
import { formatDateTime, formatPercent } from '../../utils/formatters';

export default function AdminDashboardPage() {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [activity, setActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [savingId, setSavingId] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [statsRes, usersRes, actRes] = await Promise.all([
        adminService.getStats(),
        adminService.listUsers({ page: 1, pageSize: 50 }),
        adminService.getActivity(20),
      ]);
      setStats(statsRes);
      setUsers(usersRes.items || []);
      setActivity(actRes.items || []);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleRoleUpdate = async (userId, role, isActive) => {
    setSavingId(userId);
    setError(null);
    try {
      await adminService.updateUserRole(userId, { role, is_active: isActive });
      await loadAll();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSavingId(null);
    }
  };

  if (loading) return <Spinner label="Loading administrator console..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Administrator Console</h1>
        <p className="mt-1 text-sm text-slate-500">
          Manage clinician accounts, roles, system statistics, and screening activity.
        </p>
      </div>

      {error && <Alert variant="error">{error}</Alert>}

      {stats && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Total Users"
              value={stats.total_users}
              helper={`${stats.total_doctors} doctors · ${stats.total_admins} admins`}
              icon={ShieldCheck}
            />
            <StatCard label="Patients" value={stats.total_patients} icon={Users} />
            <StatCard
              label="AI Screenings"
              value={stats.total_predictions}
              helper={`${stats.referable_count} referable (≥ 2)`}
              icon={Activity}
              accent="amber"
            />
            <StatCard
              label="Reports Generated"
              value={stats.total_reports}
              helper={`${stats.total_reviews} clinician reviews`}
              icon={FileText}
              accent="green"
            />
          </div>

          <SeverityDistributionChart distribution={stats.grade_distribution} />
        </>
      )}

      <Card title="Doctor & Admin Account Management" bodyClass="p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-5 py-3">User</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Controls</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-5 py-3">
                    <div className="font-medium text-slate-900">{u.full_name || '—'}</div>
                    <div className="text-xs text-slate-500">{u.email}</div>
                  </td>
                  <td className="px-5 py-3">
                    <Badge variant={u.role === 'admin' ? 'blue' : 'neutral'}>{u.role}</Badge>
                  </td>
                  <td className="px-5 py-3">
                    <Badge variant={u.is_active ? 'green' : 'red'}>
                      {u.is_active ? 'Active' : 'Inactive'}
                    </Badge>
                  </td>
                  <td className="px-5 py-3 text-right">
                    <div className="flex justify-end gap-2">
                      <select
                        className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs"
                        value={u.role}
                        disabled={savingId === u.id}
                        onChange={(e) => handleRoleUpdate(u.id, e.target.value, u.is_active)}
                        aria-label={`Role for ${u.email}`}
                      >
                        <option value="doctor">doctor</option>
                        <option value="admin">admin</option>
                      </select>
                      <button
                        type="button"
                        disabled={savingId === u.id}
                        onClick={() => handleRoleUpdate(u.id, u.role, !u.is_active)}
                        className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {users.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-5 py-6 text-center text-xs text-slate-500">
                    No user profiles returned.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title="Recent Screening Activity" bodyClass="p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-5 py-3">Patient</th>
                <th className="px-5 py-3">Predicted Grade</th>
                <th className="px-5 py-3">Confidence</th>
                <th className="px-5 py-3">Model</th>
                <th className="px-5 py-3">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {activity.map((item) => (
                <tr key={item.id}>
                  <td className="px-5 py-3 text-slate-900">
                    {item.patients?.full_name || '—'}
                    <div className="text-xs text-slate-500">
                      {item.patients?.medical_record_number || ''}
                    </div>
                  </td>
                  <td className="px-5 py-3">
                    <DRGradeBadge grade={item.predicted_class} />
                  </td>
                  <td className="px-5 py-3 text-slate-700">{formatPercent(item.confidence)}</td>
                  <td className="px-5 py-3 text-xs text-slate-500">{item.model_version}</td>
                  <td className="px-5 py-3 text-xs text-slate-500">
                    {formatDateTime(item.created_at)}
                  </td>
                </tr>
              ))}
              {activity.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-5 py-6 text-center text-xs text-slate-500">
                    No screening activity recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
