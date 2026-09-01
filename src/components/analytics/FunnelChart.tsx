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

  const colors = ['#2F4B9E', '#0E7C86', '#1E8E5A', '#B7791F', '#2F4B9E'];

  return (
    <Card padding="md" className="space-y-4">
      <div>
        <h3 className="text-sm font-semibold text-text-primary">Opportunity Conversion Funnel</h3>
        <p className="text-xs text-text-secondary">Lead conversion from raw discovery to qualified AI call outcome</p>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
            <XAxis dataKey="stage" tick={{ fontSize: 11, fill: '#5B6178' }} />
            <YAxis tick={{ fontSize: 11, fill: '#5B6178' }} allowDecimals={false} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#FFFFFF',
                borderColor: '#E2E5EE',
                borderRadius: '6px',
                fontSize: '12px',
                color: '#12172B'
              }}
            />
            <Bar dataKey="count" radius={[4, 4, 0, 0]}>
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
