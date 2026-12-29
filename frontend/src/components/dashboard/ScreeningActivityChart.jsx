import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import Card from '../common/Card';

const RANGES = [
  { value: 7, label: '7d' },
  { value: 30, label: '30d' },
  { value: 90, label: '90d' },
];

export default function ScreeningActivityChart({
  series = [],
  days = 30,
  onChangeDays,
  loading = false,
}) {
  const totalInRange = series.reduce((sum, pt) => sum + Number(pt.count || 0), 0);
  const tickInterval = days === 90 ? 14 : days === 30 ? 4 : 0;

  return (
    <Card
      title="Screening Activity"
      subtitle={`${totalInRange} screening${totalInRange === 1 ? '' : 's'} in the last ${days} days`}
      action={
        <div
          className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-semibold"
          role="group"
          aria-label="Activity time range"
        >
          {RANGES.map((r) => (
            <button
              key={r.value}
              type="button"
              disabled={loading}
              onClick={() => onChangeDays(r.value)}
              className={`rounded-md px-2.5 py-1 transition-colors ${
                days === r.value
                  ? 'bg-white text-clinical-800 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              {r.label}
            </button>
          ))}
        </div>
      }
    >
      <div className="h-60 w-full">
        {series.length === 0 ? (
          <div className="flex h-full items-center justify-center text-xs text-slate-500">
            No activity data available for this period.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={series} margin={{ top: 10, right: 12, left: -16, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
              <XAxis
                dataKey="label"
                interval={tickInterval}
                tick={{ fontSize: 11, fill: '#475569' }}
                tickLine={false}
              />
              <YAxis
                allowDecimals={false}
                tick={{ fontSize: 11, fill: '#475569' }}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
                formatter={(val) => [`${val} screening${val === 1 ? '' : 's'}`, 'Count']}
                labelFormatter={(label, payload) => payload?.[0]?.payload?.date || label}
                contentStyle={{
                  borderRadius: '8px',
                  borderColor: '#cbd5e1',
                  fontSize: '12px',
                }}
              />
              <Line
                type="monotone"
                dataKey="count"
                stroke="#1d4ed8"
                strokeWidth={2.2}
                dot={days <= 7 ? { r: 3.5, fill: '#1d4ed8' } : false}
                activeDot={{ r: 5, fill: '#1d4ed8' }}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </Card>
  );
}
