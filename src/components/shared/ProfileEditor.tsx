import React from 'react';
import { Plus, Trash2 } from 'lucide-react';
import type { BusinessProfile, Faq, Icp, Service } from '../../lib/types';
import { ChipsInput, Input, Label, Textarea } from '../ui/Field';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { useI18n } from '../../lib/i18n';

export type ProfileDraft = Pick<
  BusinessProfile,
  'companyName' | 'website' | 'industry' | 'location' | 'description' | 'services' | 'valuePropositions' | 'icp' | 'faqs' | 'searchQueries'
>;

export function toDraft(p: BusinessProfile): ProfileDraft {
  return {
    companyName: p.companyName,
    website: p.website,
    industry: p.industry,
    location: p.location,
    description: p.description,
    services: p.services,
    valuePropositions: p.valuePropositions,
    icp: p.icp,
    faqs: p.faqs,
    searchQueries: p.searchQueries
  };
}

const ICP_FIELDS: { key: keyof Icp; label: string; hint: string }[] = [
  { key: 'target_industries', label: 'Target industries', hint: 'who buys from you' },
  { key: 'company_sizes', label: 'Company sizes', hint: 'e.g. 51-200' },
  { key: 'locations', label: 'Target locations', hint: 'countries, regions or "Global"' },
  { key: 'buyer_titles', label: 'Buyer job titles', hint: 'decision makers' },
  { key: 'keywords', label: 'Buying keywords', hint: 'terms buyers use' },
  { key: 'excluded_industries', label: 'Excluded industries', hint: 'never target' }
];

const INDIVIDUAL_ICP_FIELDS: { key: keyof Icp; label: string; hint: string }[] = [
  { key: 'target_industries', label: 'Client industries', hint: 'who hires you' },
  { key: 'company_sizes', label: 'Client sizes', hint: 'e.g. startups, 1-10, individuals' },
  { key: 'locations', label: 'Where you work', hint: 'countries, "Remote" or "Global"' },
  { key: 'buyer_titles', label: 'Who hires you', hint: 'founder, CTO, hiring manager' },
  { key: 'keywords', label: 'Keywords clients use', hint: 'terms in project posts' },
  { key: 'excluded_industries', label: 'Excluded industries', hint: 'never target' }
];

export const ProfileEditor: React.FC<{ value: ProfileDraft; onChange: (v: ProfileDraft) => void; individual?: boolean }> = ({
  value,
  onChange,
  individual = false
}) => {
  const { t } = useI18n();
  const set = <K extends keyof ProfileDraft>(k: K, v: ProfileDraft[K]) => onChange({ ...value, [k]: v });
  const setService = (i: number, patch: Partial<Service>) =>
    set('services', value.services.map((s, idx) => (idx === i ? { ...s, ...patch } : s)));
  const setFaq = (i: number, patch: Partial<Faq>) => set('faqs', value.faqs.map((f, idx) => (idx === i ? { ...f, ...patch } : f)));

  return (
    <div className="space-y-5">
      <Card className="space-y-4">
        <h3 className="text-sm font-semibold">{individual ? t('Your profile') : t('Company')}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <Label>{individual ? t('Name or brand') : t('Company name')}</Label>
            <Input value={value.companyName} onChange={(e) => set('companyName', e.target.value)} />
          </div>
          <div>
            <Label>{t('Website')}</Label>
            <Input value={value.website} onChange={(e) => set('website', e.target.value)} placeholder="https://" />
          </div>
          <div>
            <Label>{individual ? t('Field / specialism') : t('Industry')}</Label>
            <Input value={value.industry} onChange={(e) => set('industry', e.target.value)} />
          </div>
          <div>
            <Label>{t('Location')}</Label>
            <Input value={value.location} onChange={(e) => set('location', e.target.value)} />
          </div>
        </div>
        <div>
          <Label>{t('What you do')}</Label>
          <Textarea rows={3} value={value.description} onChange={(e) => set('description', e.target.value)} />
        </div>
        <div>
          <Label hint={t('the AI agent uses these on calls')}>{t('Value propositions')}</Label>
          <ChipsInput value={value.valuePropositions} onChange={(v) => set('valuePropositions', v)} placeholder={t('Type and press Enter')} />
        </div>
      </Card>

      <Card className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold">{individual ? t('Skills & services') : t('Products & services')}</h3>
          <Button
            size="sm"
            variant="outline"
            leftIcon={<Plus className="w-3.5 h-3.5" />}
            onClick={() => set('services', [...value.services, { name: '', description: '', keywords: [] }])}
          >
            {t('Add')}
          </Button>
        </div>
        {value.services.length === 0 && <p className="text-sm text-text-muted">{t('No services yet — add what you sell.')}</p>}
        {value.services.map((s, i) => (
          <div key={i} className="p-4 bg-canvas rounded-2xl space-y-3 border border-border-hairline">
            <div className="flex gap-2">
              <Input value={s.name} placeholder={t('Service name')} onChange={(e) => setService(i, { name: e.target.value })} />
              <button
                type="button"
                onClick={() => set('services', value.services.filter((_, idx) => idx !== i))}
                className="p-2 text-text-muted hover:text-danger rounded-lg"
                aria-label={t('Remove service')}
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
            <Textarea rows={2} value={s.description} placeholder={t('Short description')} onChange={(e) => setService(i, { description: e.target.value })} />
            <ChipsInput value={s.keywords} onChange={(k) => setService(i, { keywords: k })} placeholder={individual ? t('Skills and titles clients search for') : t('Keywords buyers use')} />
          </div>
        ))}
      </Card>

      <Card className="space-y-4">
        <h3 className="text-sm font-semibold">{individual ? t('Ideal client') : t('Ideal customer profile')}</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {(individual ? INDIVIDUAL_ICP_FIELDS : ICP_FIELDS).map((f) => (
            <div key={f.key}>
              <Label hint={t(f.hint)}>{t(f.label)}</Label>
              <ChipsInput value={value.icp[f.key] || []} onChange={(v) => set('icp', { ...value.icp, [f.key]: v })} />
            </div>
          ))}
        </div>
        <div>
          <Label hint={t('how the AI searches public sources')}>{t('Discovery search phrases')}</Label>
          <ChipsInput value={value.searchQueries} onChange={(v) => set('searchQueries', v)} placeholder={individual ? t('e.g. "need a freelance React developer"') : t('e.g. "looking for SharePoint partner"')} />
        </div>
      </Card>

      <Card className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold">{t('FAQs for the AI voice agent')}</h3>
            <p className="text-xs text-text-secondary mt-0.5">{t('The agent only states facts from these answers — review them carefully.')}</p>
          </div>
          <Button
            size="sm"
            variant="outline"
            leftIcon={<Plus className="w-3.5 h-3.5" />}
            onClick={() => set('faqs', [...value.faqs, { question: '', answer: '' }])}
          >
            {t('Add')}
          </Button>
        </div>
        {value.faqs.map((f, i) => (
          <div key={i} className="grid gap-2 p-4 bg-canvas rounded-2xl border border-border-hairline">
            <div className="flex gap-2">
              <Input value={f.question} placeholder={t('Question')} onChange={(e) => setFaq(i, { question: e.target.value })} />
              <button
                type="button"
                onClick={() => set('faqs', value.faqs.filter((_, idx) => idx !== i))}
                className="p-2 text-text-muted hover:text-danger rounded-lg"
                aria-label={t('Remove FAQ')}
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
            <Textarea rows={2} value={f.answer} placeholder={t('Answer')} onChange={(e) => setFaq(i, { answer: e.target.value })} />
          </div>
        ))}
      </Card>
    </div>
  );
};
