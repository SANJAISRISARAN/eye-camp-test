import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import Card from '../common/Card';

export default function ClinicalReviewStatsChart({
  pending = 0,
  reviewed = 0,
  referred = 0,
  highRisk = 0,
}) {
  const data = [
    { name: 'Pending Reviews', count: pending, color: '#d97706' },
    { name: 'Reviewed Cases', count: reviewed, color: '#059669' },
    { name: 'Referred Cases', count: referred, color: '#1d4ed8' },
    { name: 'High-Risk (AI 3–4)', count: highRisk, color: '#dc2626' },
  ];

  const hasAny = data.some((d) => d.count > 0);

  return (
    <Card
      title="Clinical Review Statistics"
      subtitle="Clinician confirmation progress vs. AI-flagged cases"
    >
      {!hasAny ? (
        <div className="flex h-60 items-center justify-center text-center text-xs text-slate-500">
          No screening reviews or cases recorded yet.
        </div>
      ) : (
        <div className="space-y-3">
          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data}
                layout="vertical"
                margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: '#475569' }}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={124}
                  tick={{ fontSize: 11.5, fill: '#334155' }}
                />
                <Tooltip
                  cursor={{ fill: '#f1f5f9' }}
                  formatter={(val) => [val, 'Cases']}
                  contentStyle={{
                    borderRadius: '8px',
                    borderColor: '#cbd5e1',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" radius={[0, 6, 6, 0]} barSize={20}>
                  {data.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-[11px] text-slate-500">
            AI-flagged high-risk counts (Grade 3–4) remain preliminary until confirmed by a
            clinician review.
          </p>
        </div>
      )}
    </Card>
  );
}
