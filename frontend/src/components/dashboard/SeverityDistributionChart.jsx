import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import Card from '../common/Card';
import { DR_CLASSES } from '../../constants/drClasses';

export default function SeverityDistributionChart({ distribution = {} }) {
  const chartData = DR_CLASSES.map((cls) => ({
    id: cls.id,
    name: `Grade ${cls.id} – ${cls.label}`,
    value: Number(distribution[String(cls.id)] || 0),
    color: cls.color,
  }));

  const total = chartData.reduce((sum, item) => sum + item.value, 0);

  return (
    <Card
      title="DR Severity Distribution"
      subtitle="All AI screening predictions across grades 0–4"
    >
      {total === 0 ? (
        <div className="flex h-64 items-center justify-center text-center text-xs text-slate-500">
          No screening predictions recorded yet. Run a retinal screening to populate severity distribution.
        </div>
      ) : (
        <div className="grid grid-cols-1 items-center gap-4 sm:grid-cols-12">
          <div className="h-60 w-full sm:col-span-6">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={chartData.filter((d) => d.value > 0)}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={54}
                  outerRadius={86}
                  paddingAngle={2}
                >
                  {chartData
                    .filter((d) => d.value > 0)
                    .map((entry) => (
                      <Cell key={entry.id} fill={entry.color} stroke="#ffffff" strokeWidth={2} />
                    ))}
                </Pie>
                <Tooltip
                  formatter={(val, name) => [
                    `${val} (${total > 0 ? ((val / total) * 100).toFixed(1) : 0}%)`,
                    name,
                  ]}
                  contentStyle={{
                    borderRadius: '8px',
                    borderColor: '#cbd5e1',
                    fontSize: '12px',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="space-y-2.5 sm:col-span-6">
            {chartData.map((item) => {
              const pct = total > 0 ? ((item.value / total) * 100).toFixed(1) : '0.0';
              return (
                <div key={item.id} className="flex items-center justify-between gap-2 text-xs">
                  <div className="flex min-w-0 items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: item.color }}
                      aria-hidden="true"
                    />
                    <span className="truncate font-medium text-slate-700">{item.name}</span>
                  </div>
                  <div className="shrink-0 font-semibold text-slate-900">
                    {item.value}{' '}
                    <span className="font-normal text-slate-500">({pct}%)</span>
                  </div>
                </div>
              );
            })}
            <div className="border-t border-slate-100 pt-2 text-[11px] text-slate-500">
              Total predictions: <strong className="text-slate-700">{total}</strong>
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}
