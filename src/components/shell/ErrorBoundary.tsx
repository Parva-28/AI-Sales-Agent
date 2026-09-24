import React from 'react';
import { useI18n } from '../../lib/i18n';

interface State {
  error: Error | null;
}

/** The crash notice. A function component, because the boundary itself is a class and cannot call hooks. */
const CrashNotice: React.FC<{ error: Error; onRetry: () => void }> = ({ error, onRetry }) => {
  const { t } = useI18n();
  return (
    <div className="min-h-[60vh] flex items-center justify-center p-5">
      <div className="max-w-xl w-full bg-surface border-[1.5px] border-ink shadow-elevated">
        <div className="px-4 py-2.5 border-b-[1.5px] border-ink bg-coral-tint">
          <span className="term-label">▪ {t('SCREEN CRASHED // THE REST OF THE APP STILL WORKS')}</span>
        </div>
        <div className="p-4 space-y-3">
          <p className="text-sm text-text-secondary">
            {t('Something in this screen threw an error. Your data is safe — nothing was lost on the server.')}
          </p>
          <pre className="p-3 bg-surface-dim border border-ink text-xs overflow-x-auto whitespace-pre-wrap">
            {error.message}
          </pre>
          <div className="flex gap-2">
            <button
              onClick={onRetry}
              className="px-4 py-2 bg-brand text-ink border-[1.5px] border-ink font-mono text-[11px] font-bold uppercase tracking-term shadow-xs press"
            >
              {t('Try again')}
            </button>
            <button
              onClick={() => window.location.reload()}
              className="px-4 py-2 bg-surface text-ink border-[1.5px] border-ink font-mono text-[11px] font-bold uppercase tracking-term shadow-xs press"
            >
              {t('Reload the page')}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

/**
 * A render crash used to blank the whole app (React unmounts the tree and you get
 * a white page). This catches it, keeps the shell usable and shows what broke.
 */
export class ErrorBoundary extends React.Component<{ children: React.ReactNode }, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    // Keep the detail in the console for debugging; the UI stays readable.
    console.error('Screen crashed:', error, info.componentStack);
  }

  render() {
    const { error } = this.state;
    if (!error) return this.props.children;
    return <CrashNotice error={error} onRetry={() => this.setState({ error: null })} />;
  }
}
