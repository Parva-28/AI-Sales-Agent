import React from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';
import { Card } from '../ui/Card';

export const ScoreDistribution: React.FC = () => {
  const data = [
    { range: '0 - 40 (Low)', count: 5, fill: '#FF6B6B' },
    { range: '41 - 60 (Mid)', count: 5, fill: '#F59E0B' },
    { range: '61 - 80 (Good)', count: 2, fill: '#06B6D4' },
    { range: '81 - 100 (High)', count: 5, fill: '#10B981' }
  ];

  return (
    <Card padding="md" className="space-y-4">
      <div>
        <h3 className="text-sm font-bold text-slate-900 tracking-tight">Opportunity Fit Score Distribution</h3>
        <p className="text-xs text-text-secondary">Histogram distribution across 17 seeded benchmark records</p>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
            <XAxis dataKey="range" tick={{ fontSize: 11, fill: '#64748B' }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 11, fill: '#64748B' }} allowDecimals={false} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#FFFFFF',
                borderColor: '#EAEFF5',
                borderRadius: '16px',
                fontSize: '12px',
                boxShadow: '0 4px 20px -2px rgba(15,23,42,0.08)'
              }}
            />
            <Bar dataKey="count" radius={[8, 8, 0, 0]}>
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.fill} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};
