import React, { useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell
} from 'recharts';
import { Calendar } from 'lucide-react';

export const IncomeBreakdownWidget: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'day' | 'week' | 'month'>('day');

  const breakdownData = [
    { name: 'Marketing Channels', value: 15000, color: '#8B5CF6', display: '$15.00K' },
    { name: 'Offline Channels', value: 5000, color: '#CEF500', display: '$5.00K' },
    { name: 'Direct Sales', value: 2500, color: '#FF6B6B', display: '$2.50K' },
    { name: 'Others Channels', value: 2500, color: '#06B6D4', display: '$2.50K' }
  ];

  return (
    <div className="bg-surface border border-border-hairline rounded-3xl p-6 shadow-card space-y-4">
      {/* Header with Title and Segmented Day | Week | Month Toggle */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="text-sm font-bold text-slate-900 tracking-tight">
          Income Breakdown
        </h3>
        <div className="inline-flex items-center bg-slate-100/80 p-1 rounded-full border border-border-hairline text-xs font-semibold">
          <button
            onClick={() => setActiveTab('day')}
            className={`px-3 py-1 rounded-full transition-all cursor-pointer ${
              activeTab === 'day'
                ? 'bg-brand text-slate-950 font-bold shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Day
          </button>
          <button
            onClick={() => setActiveTab('week')}
            className={`px-3 py-1 rounded-full transition-all cursor-pointer ${
              activeTab === 'week'
                ? 'bg-brand text-slate-950 font-bold shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Week
          </button>
          <button
            onClick={() => setActiveTab('month')}
            className={`px-3 py-1 rounded-full transition-all cursor-pointer ${
              activeTab === 'month'
                ? 'bg-brand text-slate-950 font-bold shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Month
          </button>
          <button className="p-1 text-slate-400 hover:text-slate-600 rounded-full cursor-pointer ml-0.5" title="Custom date">
            <Calendar className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Donut Chart with Center Total */}
      <div className="relative h-44 w-full flex items-center justify-center">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={breakdownData}
              cx="50%"
              cy="50%"
              innerRadius={52}
              outerRadius={72}
              paddingAngle={3}
              dataKey="value"
              stroke="none"
            >
              {breakdownData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} />
              ))}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
          <span className="text-2xl font-black text-slate-900 num-mono tracking-tight">$25K</span>
          <span className="text-[10px] font-bold text-slate-400 uppercase">Pipeline</span>
        </div>
      </div>

      {/* Legend matching Screenshot 3 */}
      <div className="grid grid-cols-2 gap-y-2 gap-x-4 pt-1 border-t border-slate-100 text-xs">
        {breakdownData.map((item) => (
          <div key={item.name} className="flex items-center justify-between gap-1.5">
            <div className="flex items-center gap-1.5 truncate">
              <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: item.color }} />
              <span className="text-slate-500 text-[11px] truncate">{item.name}</span>
            </div>
            <span className="font-bold text-slate-900 num-mono text-[11px] shrink-0">{item.display}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export const ActivityOrdersWidget: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'day' | 'month' | 'custom'>('month');

  const activityData = [
    { name: 'Jan', data1: 65, data2: 45 },
    { name: 'Feb', data1: 59, data2: 52 },
    { name: 'Mar', data1: 80, data2: 60 },
    { name: 'Apr', data1: 81, data2: 55 },
    { name: 'May', data1: 56, data2: 70 },
    { name: 'Jun', data1: 95, data2: 68 },
    { name: 'Jul', data1: 72, data2: 85 },
    { name: 'Aug', data1: 88, data2: 62 },
    { name: 'Sep', data1: 90, data2: 74 },
    { name: 'Oct', data1: 82, data2: 58 },
    { name: 'Nov', data1: 94, data2: 64 }
  ];

  return (
    <div className="bg-surface border border-border-hairline rounded-3xl p-6 shadow-card space-y-4">
      {/* Header with Title and Segmented Day | Month Toggle */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <h3 className="text-sm font-bold text-slate-900 tracking-tight">
            Orders & Buying Intent
          </h3>
          <p className="text-[11px] text-slate-400">Activity trends across benchmark signals</p>
        </div>
        <div className="inline-flex items-center bg-slate-100/80 p-1 rounded-full border border-border-hairline text-xs font-semibold">
          <button
            onClick={() => setActiveTab('day')}
            className={`px-3 py-1 rounded-full transition-all cursor-pointer ${
              activeTab === 'day'
                ? 'bg-brand text-slate-950 font-bold shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Day
          </button>
          <button
            onClick={() => setActiveTab('month')}
            className={`px-3 py-1 rounded-full transition-all cursor-pointer ${
              activeTab === 'month'
                ? 'bg-brand text-slate-950 font-bold shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Month
          </button>
          <button className="p-1 text-slate-400 hover:text-slate-600 rounded-full cursor-pointer ml-0.5" title="Calendar">
            <Calendar className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Smooth Area Chart */}
      <div className="h-44 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={activityData} margin={{ top: 10, right: 10, left: -25, bottom: 0 }}>
            <defs>
              <linearGradient id="purpleGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.25} />
                <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0.0} />
              </linearGradient>
              <linearGradient id="coralGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#FF6B6B" stopOpacity={0.2} />
                <stop offset="95%" stopColor="#FF6B6B" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#94A3B8' }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 10, fill: '#94A3B8' }} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#FFFFFF',
                borderColor: '#EAEFF5',
                borderRadius: '16px',
                fontSize: '11px',
                boxShadow: '0 4px 20px -2px rgba(15,23,42,0.08)'
              }}
            />
            <Area
              type="monotone"
              dataKey="data1"
              stroke="#8B5CF6"
              strokeWidth={2.5}
              fillOpacity={1}
              fill="url(#purpleGrad)"
            />
            <Area
              type="monotone"
              dataKey="data2"
              stroke="#FF6B6B"
              strokeWidth={2.5}
              fillOpacity={1}
              fill="url(#coralGrad)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Legend */}
      <div className="flex items-center justify-center gap-6 pt-1 border-t border-slate-100 text-xs">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-accent" />
          <span className="text-slate-600 font-medium text-[11px]">Intent Signals (Data 1)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-coral" />
          <span className="text-slate-600 font-medium text-[11px]">Qualified Calls (Data 2)</span>
        </div>
      </div>
    </div>
  );
};
