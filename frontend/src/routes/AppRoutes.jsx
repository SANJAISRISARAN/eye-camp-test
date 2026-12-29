import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import AppShell from '../components/layout/AppShell';
import ProtectedRoute from './ProtectedRoute';
import RoleRoute from './RoleRoute';
import LoginPage from '../pages/auth/LoginPage';
import RegisterPage from '../pages/auth/RegisterPage';
import DoctorDashboardPage from '../pages/dashboard/DoctorDashboardPage';
import AdminDashboardPage from '../pages/dashboard/AdminDashboardPage';
import PatientsListPage from '../pages/patients/PatientsListPage';
import PatientDetailPage from '../pages/patients/PatientDetailPage';
import AppointmentsPage from '../pages/appointments/AppointmentsPage';
import ScreeningPage from '../pages/screening/ScreeningPage';
import ScreeningHistoryPage from '../pages/history/ScreeningHistoryPage';
import ReportsPage from '../pages/reports/ReportsPage';
import ReportDetailPage from '../pages/reports/ReportDetailPage';
import SettingsPage from '../pages/settings/SettingsPage';

function HistoryRedirect() {
  const { search } = useLocation();
  return <Navigate to={`/screening-history${search}`} replace />;
}

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<DoctorDashboardPage />} />
          <Route path="/patients" element={<PatientsListPage />} />
          <Route path="/patients/:patientId" element={<PatientDetailPage />} />
          <Route path="/appointments" element={<AppointmentsPage />} />
          <Route path="/screening" element={<ScreeningPage />} />
          <Route path="/screening-history" element={<ScreeningHistoryPage />} />
          <Route path="/history" element={<HistoryRedirect />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/reports/:predictionId" element={<ReportDetailPage />} />
          <Route path="/settings" element={<SettingsPage />} />

          <Route element={<RoleRoute allowedRoles={['admin']} />}>
            <Route path="/admin" element={<AdminDashboardPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
