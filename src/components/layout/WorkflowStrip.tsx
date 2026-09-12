import { useLocation } from 'react-router-dom';
import { Compass, ChartNoAxesCombined, PhoneCall, UserCheck } from 'lucide-react';

const stages = [
  { label: 'Discover', detail: 'Find buying signals', icon: Compass },
  { label: 'Score', detail: 'Review fit & evidence', icon: ChartNoAxesCombined },
  { label: 'Qualify', detail: 'Have a conversation', icon: PhoneCall },
  { label: 'Handoff', detail: 'Prepare the next step', icon: UserCheck },
];

export function WorkflowStrip() {
  const { pathname } = useLocation();
  const active = pathname.startsWith('/discover') ? 0
    : pathname.startsWith('/leads') ? 1
    : pathname.startsWith('/campaigns') ? 2
    : pathname.startsWith('/calls/') ? 3 : -1;

  if (active === -1 && pathname !== '/dashboard') return null;

  return (
    <section aria-label="Sales workflow" className="rounded-3xl border border-border-hairline bg-surface shadow-card overflow-hidden">
      <ol className="grid grid-cols-2 md:grid-cols-4 gap-1.5 p-2">
        {stages.map(({ label, detail, icon: Icon }, index) => (
          <li key={label} aria-current={active === index ? 'step' : undefined}
            className={`flex items-center gap-3 rounded-2xl px-3.5 py-3 transition-all ${active === index ? 'bg-[#F4FDCE] text-slate-950 ring-1 ring-inset ring-brand/40 shadow-xs' : 'text-text-secondary hover:bg-slate-50'}`}>
            <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl transition-all ${active === index ? 'bg-brand text-slate-950 font-bold shadow-sm shadow-brand/30' : 'bg-slate-100 text-slate-600'}`}>
              <Icon className="h-4 w-4" aria-hidden="true" />
            </span>
            <div>
              <p className="text-sm font-bold"><span className="num-mono mr-1.5 opacity-70">0{index + 1}</span>{label}</p>
              <p className="text-xs text-text-secondary mt-0.5">{detail}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
