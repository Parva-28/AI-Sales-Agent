import React from 'react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

type Point = { date: string; leads: number; calls: number; interested: number };

/**
 * The Overview's 30-day activity chart. Its own module so the chart library
 * (the largest dependency in the app) loads after the page, not before it.
 */
const ActivityChart: React.FC<{ series: Point[]; labels: { leads: string; calls: string; hot: string } }> = ({
  series,
  labels
}) => (
  <ResponsiveContainer width="100%" height="100%">
    <AreaChart data={series} margin={{ left: -20, right: 8 }}>
      <CartesianGrid strokeDasharray="2 4" stroke="var(--color-border-soft)" />
      <XAxis dataKey="date" tickFormatter={(d: string) => d.slice(5)} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
      <YAxis allowDecimals={false} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
      <Tooltip contentStyle={{ backgroundColor: 'var(--color-surface)', borderColor: 'var(--color-border-soft)', color: 'var(--color-ink)' }} />
      <Area type="monotone" dataKey="leads" name={labels.leads} stroke="var(--color-accent)" fill="var(--color-accent)" fillOpacity={0.18} />
      <Area type="monotone" dataKey="calls" name={labels.calls} stroke="var(--color-ink)" fill="var(--color-ink)" fillOpacity={0.12} />
      <Area type="monotone" dataKey="interested" name={labels.hot} stroke="var(--color-success)" fill="var(--color-brand)" fillOpacity={0.3} />
    </AreaChart>
  </ResponsiveContainer>
);

export default ActivityChart;
