import React, { useState } from 'react';
import { clsx } from 'clsx';
import { X } from 'lucide-react';

const inputBase =
  'w-full px-3 py-2 text-sm bg-surface border border-border-hairline rounded-ctrl text-text-primary placeholder:text-slate-400 focus:outline-none focus:border-accent focus:ring-2 focus:ring-accent/15 transition-all disabled:bg-canvas disabled:text-text-muted';

export const Label: React.FC<{ children: React.ReactNode; hint?: string; htmlFor?: string }> = ({ children, hint, htmlFor }) => (
  <label htmlFor={htmlFor} className="block text-xs font-semibold text-text-primary mb-1">
    {children}
    {hint && <span className="font-normal text-text-muted ml-1">— {hint}</span>}
  </label>
);

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => <input ref={ref} className={clsx(inputBase, className)} {...props} />
);
Input.displayName = 'Input';

export const Textarea: React.FC<React.TextareaHTMLAttributes<HTMLTextAreaElement>> = ({ className, ...props }) => (
  <textarea className={clsx(inputBase, 'resize-y leading-relaxed', className)} {...props} />
);

export const Select: React.FC<React.SelectHTMLAttributes<HTMLSelectElement>> = ({ className, children, ...props }) => (
  <select className={clsx(inputBase, 'pr-8 cursor-pointer', className)} {...props}>
    {children}
  </select>
);

export const Toggle: React.FC<{
  checked: boolean;
  onChange: (v: boolean) => void;
  label?: React.ReactNode;
  description?: React.ReactNode;
  disabled?: boolean;
}> = ({ checked, onChange, label, description, disabled }) => (
  <label className={clsx('flex items-start gap-3', disabled ? 'opacity-60 cursor-not-allowed' : 'cursor-pointer')}>
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={clsx(
        'relative mt-0.5 w-10 h-6 rounded-full transition-colors shrink-0 focus-ring',
        checked ? 'bg-accent' : 'bg-slate-300'
      )}
    >
      <span
        className={clsx(
          'absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform',
          checked && 'translate-x-4'
        )}
      />
    </button>
    {(label || description) && (
      <span>
        {label && <span className="block text-sm font-semibold text-text-primary">{label}</span>}
        {description && <span className="block text-xs text-text-secondary mt-0.5">{description}</span>}
      </span>
    )}
  </label>
);

export const ChipsInput: React.FC<{
  value: string[];
  onChange: (v: string[]) => void;
  placeholder?: string;
}> = ({ value, onChange, placeholder }) => {
  const [draft, setDraft] = useState('');
  const add = () => {
    const parts = draft
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
      .filter((s) => !value.includes(s));
    if (parts.length) onChange([...value, ...parts]);
    setDraft('');
  };
  return (
    <div className="flex flex-wrap gap-1.5 p-1.5 bg-surface border border-border-hairline rounded-ctrl focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/15">
      {value.map((chip) => (
        <span key={chip} className="inline-flex items-center gap-1 pl-2.5 pr-1 py-1 text-xs font-medium bg-accent-tint text-accent rounded-full">
          {chip}
          <button
            type="button"
            aria-label={`Remove ${chip}`}
            onClick={() => onChange(value.filter((c) => c !== chip))}
            className="p-0.5 rounded-full hover:bg-white/70"
          >
            <X className="w-3 h-3" />
          </button>
        </span>
      ))}
      <input
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ',') {
            e.preventDefault();
            add();
          } else if (e.key === 'Backspace' && !draft && value.length) {
            onChange(value.slice(0, -1));
          }
        }}
        onBlur={add}
        placeholder={value.length ? '' : placeholder}
        className="flex-1 min-w-[8rem] px-1.5 py-1 text-sm bg-transparent focus:outline-none"
      />
    </div>
  );
};
