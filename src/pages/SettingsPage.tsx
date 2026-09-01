import React, { useState } from 'react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Save, CheckCircle2 } from 'lucide-react';
import { VERTICAL_ANCHOR } from '../config/constants';

export const SettingsPage: React.FC = () => {
  const [companyName, setCompanyName] = useState(VERTICAL_ANCHOR.companyName);
  const [language, setLanguage] = useState<'en' | 'hi'>('en');
  const [savedToast, setSavedToast] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedToast(true);
    setTimeout(() => setSavedToast(false), 3000);
  };

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div className="flex items-center justify-between border-b border-border-hairline pb-4">
        <div>
          <h2 className="text-base font-semibold text-text-primary tracking-tight">
            Workspace & AI Preferences Settings
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Configure organization settings, default voice language & API parameters
          </p>
        </div>

        {savedToast && (
          <Badge variant="success" size="md" icon={<CheckCircle2 className="w-3.5 h-3.5" />}>
            Settings Saved
          </Badge>
        )}
      </div>

      <Card padding="md" className="space-y-4">
        <form onSubmit={handleSave} className="space-y-4 text-xs">
          <div>
            <label className="block font-semibold text-text-primary mb-1">
              Workspace Organization Name
            </label>
            <input
              type="text"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block font-semibold text-text-primary mb-1">
                Default Voice Agent Language
              </label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value as any)}
                className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
              >
                <option value="en">English (UK / US)</option>
                <option value="hi">Hindi (Proof of Concept)</option>
              </select>
            </div>

            <div>
              <label className="block font-semibold text-text-primary mb-1">
                Data Confidence Threshold
              </label>
              <select className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring">
                <option value="high">High Confidence Only (≥ 80%)</option>
                <option value="medium">Medium & High (≥ 50%)</option>
              </select>
            </div>
          </div>

          <div className="pt-3 flex justify-end">
            <Button
              type="submit"
              variant="brand"
              size="md"
              leftIcon={<Save className="w-4 h-4" />}
            >
              Save Preference Settings
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};
