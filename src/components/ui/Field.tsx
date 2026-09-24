import React, { useState } from 'react';
import { clsx } from 'clsx';
import { X } from 'lucide-react';
import { useI18n } from '../../lib/i18n';

// Sharp rectangular enclosure; focus casts a hard offset block instead of a blurred ring.
const inputBase =
  'w-full px-3 py-2 text-sm bg-surface border-[1.5px] border-border-soft text-text-primary placeholder:text-text-muted ' +
  'placeholder:font-mono placeholder:text-xs focus:outline-none focus:shadow-xs transition-shadow duration-100 ' +
  'disabled:bg-surface-dim disabled:text-text-muted';

export const Label: React.FC<{ children: React.ReactNode; hint?: string; htmlFor?: string }> = ({ children, hint, htmlFor }) => (
  <label htmlFor={htmlFor} className="block term-label text-text-primary mb-1.5">
    {children}
    {hint && <span className="font-normal normal-case tracking-normal text-text-muted ml-1.5">// {hint}</span>}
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
  <select className={clsx(inputBase, 'pr-8 cursor-pointer font-mono text-xs uppercase tracking-wide', className)} {...props}>
    {children}
  </select>
);

/** A mechanical switch: square track, hard stroke, the knob slides with no easing blur. */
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
        'relative mt-0.5 w-10 h-6 border-[1.5px] border-ink transition-colors shrink-0 focus-ring',
        checked ? 'bg-brand' : 'bg-surface'
      )}
    >
      <span
        className={clsx(
          'absolute top-[2px] left-[2px] w-[16px] h-[16px] bg-ink transition-transform duration-100',
          checked && 'translate-x-[16px]'
        )}
      />
    </button>
    {(label || description) && (
      <span>
        {label && <span className="block text-sm font-semibold text-text-primary">{label}</span>}
        {description && <span className={clsx('block text-xs mt-0.5', disabled ? 'text-ink' : 'text-text-secondary')}>{description}</span>}
      </span>
    )}
  </label>
);

export const ChipsInput: React.FC<{
  value: string[];
  onChange: (v: string[]) => void;
  placeholder?: string;
}> = ({ value, onChange, placeholder }) => {
  const { t } = useI18n();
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
    <div className="flex flex-wrap gap-1.5 p-1.5 bg-surface border-[1.5px] border-ink focus-within:shadow-xs transition-shadow">
      {value.map((chip) => (
        <span
          key={chip}
          className="inline-flex items-center gap-1 pl-2.5 pr-1 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-term bg-accent-tint text-accent border border-ink rounded-full"
        >
          {chip}
          <button
            type="button"
            aria-label={t('Remove {item}', { item: chip })}
            onClick={() => onChange(value.filter((c) => c !== chip))}
            className="p-0.5 hover:bg-white/70 rounded-full"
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
        className="flex-1 min-w-[8rem] px-1.5 py-1 text-sm bg-transparent focus:outline-none placeholder:font-mono placeholder:text-xs placeholder:text-text-muted"
      />
    </div>
  );
};
