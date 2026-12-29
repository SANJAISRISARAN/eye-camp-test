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
import { DR_CLASSES } from '../../constants/drClasses';

export default function ProbabilityChart({ allClasses, probabilitiesMap, predictedClass }) {
  const data = allClasses
    ? allClasses.map((c) => ({
        name: `${c.class_id} — ${c.label}`,
        probability: Number(c.probability_pct),
        color: c.is_predicted ? c.color : '#cbd5e1',
      }))
    : DR_CLASSES.map((c) => {
        const raw = Number(probabilitiesMap?.[String(c.id)] || 0);
        return {
          name: `${c.id} — ${c.label}`,
          probability: Number((raw * 100).toFixed(2)),
          color: Number(predictedClass) === c.id ? c.color : '#cbd5e1',
        };
      });

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 6, right: 28, left: 10, bottom: 6 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
          <XAxis
            type="number"
            domain={[0, 100]}
            tickFormatter={(v) => `${v}%`}
            tick={{ fontSize: 11, fill: '#475569' }}
          />
          <YAxis
            type="category"
            dataKey="name"
            width={132}
            tick={{ fontSize: 11.5, fill: '#0f172a' }}
          />
          <Tooltip
            formatter={(val) => [`${val}%`, 'Probability']}
            contentStyle={{
              borderRadius: '8px',
              borderColor: '#cbd5e1',
              fontSize: '12px',
            }}
          />
          <Bar dataKey="probability" radius={[0, 6, 6, 0]}>
            {data.map((entry) => (
              <Cell key={entry.name} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
