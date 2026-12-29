import { Link } from 'react-router-dom';
import { formatDate } from '../../utils/formatters';

function calcAge(dob) {
  if (!dob) return null;
  const birth = new Date(dob);
  if (Number.isNaN(birth.getTime())) return null;
  const today = new Date();
  let age = today.getFullYear() - birth.getFullYear();
  const m = today.getMonth() - birth.getMonth();
  if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age -= 1;
  return age >= 0 && age < 130 ? age : null;
}

export default function PatientTable({ patients = [] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left">
        <thead className="border-b border-[#E2E8F0] bg-slate-50/70">
          <tr>
            <th className="table-th">Patient ID</th>
            <th className="table-th">Name</th>
            <th className="table-th">Demographics</th>
            <th className="table-th">Diabetes</th>
            <th className="table-th">Registered</th>
            <th className="table-th text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#E2E8F0]">
          {patients.map((pt) => {
            const age = calcAge(pt.date_of_birth);
            return (
              <tr key={pt.id} className="transition-colors hover:bg-slate-50/70">
                <td className="table-td font-mono text-xs text-[#475569]">
                  {pt.medical_record_number}
                </td>
                <td className="table-td font-medium text-[#0F172A]">{pt.full_name}</td>
                <td className="table-td text-xs text-[#64748B]">
                  <span className="capitalize">{pt.sex}</span>
                  {age != null ? ` · ${age} yrs` : pt.date_of_birth ? ` · ${formatDate(pt.date_of_birth)}` : ''}
                </td>
                <td className="table-td text-xs text-[#475569]">
                  {pt.diabetes_type || '—'}
                  {pt.diabetes_duration_years != null ? ` (${pt.diabetes_duration_years}y)` : ''}
                </td>
                <td className="table-td whitespace-nowrap text-xs tabular-nums text-[#64748B]">
                  {formatDate(pt.created_at)}
                </td>
                <td className="table-td">
                  <div className="flex items-center justify-end gap-3 text-xs font-medium">
                    <Link
                      to={`/patients/${pt.id}`}
                      className="text-[#475569] hover:text-[#0F172A]"
                    >
                      Profile
                    </Link>
                    <Link
                      to={`/screening?patientId=${pt.id}`}
                      className="text-[#2563EB] hover:underline"
                    >
                      Screen
                    </Link>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
