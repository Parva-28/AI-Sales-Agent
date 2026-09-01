import React from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts';
import { Card } from '../ui/Card';

export const ScoreDistribution: React.FC = () => {
  const data = [
    { range: '0 - 40 (Low)', count: 5, fill: '#8A90A6' },
    { range: '41 - 60 (Mid)', count: 5, fill: '#B7791F' },
    { range: '61 - 80 (Good)', count: 2, fill: '#2F4B9E' },
    { range: '81 - 100 (High)', count: 5, fill: '#0E7C86' }
  ];

  return (
    <Card padding="md" className="space-y-4">
      <div>
        <h3 className="text-sm font-semibold text-text-primary">Opportunity Fit Score Distribution</h3>
        <p className="text-xs text-text-secondary">Histogram distribution across 17 seeded benchmark records</p>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
            <XAxis dataKey="range" tick={{ fontSize: 11, fill: '#5B6178' }} />
            <YAxis tick={{ fontSize: 11, fill: '#5B6178' }} allowDecimals={false} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#FFFFFF',
                borderColor: '#E2E5EE',
                borderRadius: '6px',
                fontSize: '12px'
              }}
            />
            <Bar dataKey="count" fill="#0E7C86" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};
