import React from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';
import { Card } from '../ui/Card';

export interface FunnelChartProps {
  data?: { stage: string; count: number }[];
}

export const FunnelChart: React.FC<FunnelChartProps> = ({ data }) => {
  const chartData = data || [
    { stage: 'Discovered', count: 20 },
    { stage: 'Relevant Ops', count: 7 },
    { stage: 'High Intent', count: 5 },
    { stage: 'Contact Ready', count: 4 },
    { stage: 'Qualified Calls', count: 1 }
  ];

  const colors = ['#8B5CF6', '#06B6D4', '#CEF500', '#10B981', '#FF6B6B'];

  return (
    <Card padding="md" className="space-y-4">
      <div>
        <h3 className="text-sm font-bold text-slate-900 tracking-tight">Opportunity Conversion Funnel</h3>
        <p className="text-xs text-text-secondary">Lead conversion from raw discovery to qualified AI call outcome</p>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
            <XAxis dataKey="stage" tick={{ fontSize: 11, fill: '#64748B' }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 11, fill: '#64748B' }} allowDecimals={false} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#FFFFFF',
                borderColor: '#EAEFF5',
                borderRadius: '16px',
                fontSize: '12px',
                color: '#0F172A',
                boxShadow: '0 4px 20px -2px rgba(15,23,42,0.08)'
              }}
            />
            <Bar dataKey="count" radius={[8, 8, 0, 0]}>
              {chartData.map((_, index) => (
                <Cell key={`cell-${index}`} fill={colors[index % colors.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};
