import React, { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, FileSpreadsheet, Upload } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input, Label, Select } from '../../components/ui/Field';
import { ErrorBanner, PageHeader } from '../../components/ui/Common';
import { api, errorText } from '../../lib/api';
import { useI18n } from '../../lib/i18n';

interface Preview {
  headers: string[];
  sampleRows: string[][];
  totalRows: number;
  importableRows: number;
  skippedBeyondLimit: number;
  rowLimit: number;
  quotaRemaining: number;
  leadQuota: number;
  excelRoundedPhones: number;
  sharedContactRows: number;
  suggestedMapping: Record<string, string>;
  fields: string[];
}

interface SkippedRow {
  row: number;
  reason: string;
}

interface ImportResult {
  totalRows: number;
  created: number;
  duplicates: number;
  duplicateRows: SkippedRow[];
  invalid: SkippedRow[];
  invalidCount: number;
  overLeadLimit: number;
  overLeadLimitRows: number[];
  leadQuota: number;
  skippedBeyondLimit: number;
  rowLimit: number;
}

const TEMPLATE = 'Name,Title,Company,Website,Phone,Email,Country,Requirement,Notes\n';

export const ImportLeadsPage: React.FC = () => {
  const { t } = useI18n();
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [countryCode, setCountryCode] = useState('+91');
  const [allowShared, setAllowShared] = useState(false);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const choose = async (f: File) => {
    setFile(f);
    setAllowShared(false);
    setResult(null);
    setError(null);
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append('file', f);
      const p = await api.post<Preview>('/leads/import/preview', fd);
      setPreview(p);
      setMapping(p.suggestedMapping);
    } catch (e) {
      setError(errorText(e));
      setPreview(null);
    } finally {
      setBusy(false);
    }
  };

  const runImport = async () => {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('mapping', JSON.stringify(mapping));
      fd.append('defaultCountryCode', countryCode);
      fd.append('allowSharedContacts', String(allowShared));
      setResult(await api.post<ImportResult>('/leads/import', fd));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const downloadTemplate = () => {
    const url = URL.createObjectURL(new Blob([TEMPLATE], { type: 'text/csv' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'lead-import-template.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const mappedFields = Object.values(mapping);
  const skipped: SkippedRow[] = result
    ? [
        ...result.invalid,
        ...result.duplicateRows,
        ...result.overLeadLimitRows.map((row) => ({ row, reason: t('Monthly lead limit reached') })),
      ].sort((a, b) => a.row - b.row)
    : [];

  return (
    // Full width like the other pages: the title on the left, its buttons at the right edge,
    // and the drop zone across the page with its prompt in the middle.
    <div className="space-y-6">
      <PageHeader
        title={t('Import your leads')}
        subtitle={t('Upload a CSV or Excel file from your CRM or spreadsheet. Map the columns, and we\'ll deduplicate and validate phone numbers.')}
        actions={
          // One row beside the title; on a phone, under it and free to wrap.
          <div className="flex flex-wrap sm:flex-nowrap gap-2">
            <Link to="/settings?tab=integrations">
              <Button variant="outline">{t('Import from HubSpot')}</Button>
            </Link>
            <Button variant="outline" onClick={downloadTemplate} leftIcon={<FileSpreadsheet className="w-4 h-4" />}>
              {t('Download template')}
            </Button>
          </div>
        }
      />
      <ErrorBanner message={error} />

      <Card>
        <input ref={fileRef} type="file" accept=".csv,.xlsx" className="hidden" onChange={(e) => e.target.files?.[0] && choose(e.target.files[0])} />
        <button
          onClick={() => fileRef.current?.click()}
          className="w-full flex flex-col items-center justify-center text-center gap-2 px-6 py-10 sm:py-14 border-2 border-dashed border-border-hairline rounded-2xl hover:bg-canvas"
        >
          <Upload className="w-8 h-8 text-accent" />
          <span className="text-base font-semibold break-words">{file ? file.name : t('Choose a .csv or .xlsx file')}</span>
          <span className="text-sm text-text-muted">{t('Up to 5,000 rows. Phone or email is required per row.')}</span>
        </button>
      </Card>

      {preview && !result && (
        <Card className="space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">
              {t('Map columns · {n} rows', { n: preview.totalRows })}
              {preview.skippedBeyondLimit > 0 && (
                <span className="font-normal text-warning">
                  {' '}{t('· only the first {n} will be imported', { n: preview.rowLimit.toLocaleString() })}
                </span>
              )}
            </h2>
            <div className="w-40">
              <Label hint={t('for numbers without one')}>{t('Default country code')}</Label>
              <Input value={countryCode} onChange={(e) => setCountryCode(e.target.value)} />
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm min-w-[640px]">
              <thead>
                <tr className="text-left text-xs text-text-muted">
                  <th className="py-2 pr-3 font-medium">{t('Your column')}</th>
                  <th className="py-2 pr-3 font-medium">{t('Maps to')}</th>
                  <th className="py-2 font-medium">{t('Sample values')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline">
                {preview.headers.map((h, i) => (
                  <tr key={h + i}>
                    <td className="py-2 pr-3 font-medium">{h}</td>
                    <td className="py-2 pr-3 w-56">
                      <Select
                        value={mapping[h] || ''}
                        onChange={(e) => {
                          const next = { ...mapping };
                          if (e.target.value) next[h] = e.target.value;
                          else delete next[h];
                          setMapping(next);
                        }}
                      >
                        <option value="">{t('— ignore —')}</option>
                        {preview.fields.map((f) => (
                          <option key={f} value={f} disabled={mappedFields.includes(f) && mapping[h] !== f}>
                            {f.replace(/_/g, ' ')}
                          </option>
                        ))}
                      </Select>
                    </td>
                    <td className="py-2 text-xs text-text-muted truncate max-w-xs">
                      {preview.sampleRows
                        .map((r) => r[i])
                        .filter(Boolean)
                        .slice(0, 3)
                        .join(' · ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!mappedFields.includes('phone') && !mappedFields.includes('email') && (
            <p className="text-sm text-warning">{t('Map at least a Phone or Email column.')}</p>
          )}
          {preview.excelRoundedPhones > 0 && (
            <p className="text-sm text-warning">
              {t('{n} phone numbers were cut short by Excel (they look like 9.19877E+11) and cannot be imported. In Excel, format the Phone column as Text, re-enter the numbers and save the file again.', { n: preview.excelRoundedPhones })}
            </p>
          )}
          {preview.sharedContactRows > 0 && (
            <div className="text-sm space-y-2">
              <p className="text-warning">
                {t('{n} rows use the same phone or email as an earlier row, so they would be skipped as duplicates.', { n: preview.sharedContactRows })}
              </p>
              <label className="flex items-start gap-2 cursor-pointer">
                <input type="checkbox" className="accent-accent mt-1" checked={allowShared} onChange={(e) => setAllowShared(e.target.checked)} />
                <span>
                  {t('Keep rows that share a phone number, one lead per company')}
                  <span className="block text-xs text-text-muted">
                    {t('For a test list where every lead rings the one phone you verified. Campaigns call that number one lead at a time.')}
                  </span>
                </span>
              </label>
            </div>
          )}
          {preview.quotaRemaining < preview.importableRows && (
            <p className="text-sm text-warning">
              {t('Your plan allows {quota} new leads a month and {left} are left, so only the first {left} new contacts in this file will be added. Upgrade the plan to import the rest.', { quota: preview.leadQuota, left: preview.quotaRemaining })}
            </p>
          )}
          <div className="flex justify-end">
            <Button size="lg" isLoading={busy} disabled={!mappedFields.includes('phone') && !mappedFields.includes('email')} onClick={runImport}>
              {t('Import {n} rows', { n: preview.importableRows })}
            </Button>
          </div>
        </Card>
      )}

      {result && (
        <Card className="space-y-4">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-success" />
            <h2 className="text-base font-semibold">{t('Import complete')}</h2>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
            <div className="p-3 bg-canvas rounded-2xl">
              <div className="text-xs text-text-muted">{t('Rows')}</div>
              <div className="text-xl font-bold num-mono">{result.totalRows}</div>
            </div>
            <div className="p-3 bg-success-tint rounded-2xl">
              <div className="text-xs text-success">{t('Imported')}</div>
              <div className="text-xl font-bold num-mono text-success">{result.created}</div>
            </div>
            <div className="p-3 bg-warning-tint rounded-2xl">
              <div className="text-xs text-warning">{t('Duplicates')}</div>
              <div className="text-xl font-bold num-mono text-warning">{result.duplicates}</div>
            </div>
            <div className="p-3 bg-coral-tint rounded-2xl">
              <div className="text-xs text-rose-700">{t('Invalid')}</div>
              <div className="text-xl font-bold num-mono text-rose-700">{result.invalidCount}</div>
            </div>
          </div>
          {result.overLeadLimit > 0 && (
            <p className="text-sm text-warning">
              {t('{n} rows were not added because this month\'s lead limit ({quota}) was reached. Upgrade the plan, then import the same file again: rows already added are skipped as duplicates.', { n: result.overLeadLimit, quota: result.leadQuota })}
            </p>
          )}
          {skipped.length > 0 && (
            // Open by default: every row that was not added is listed with its reason.
            <details className="text-sm" open>
              <summary className="cursor-pointer text-text-secondary">{t('Rows not added ({n})', { n: skipped.length })}</summary>
              <ul className="mt-2 space-y-1 text-xs text-text-secondary max-h-64 overflow-y-auto">
                {skipped.map((r) => (
                  <li key={r.row}>
                    {t('Row {n}', { n: r.row })}: {r.reason}
                  </li>
                ))}
              </ul>
            </details>
          )}
          <div className="flex flex-wrap gap-2">
            <Link to="/leads?origin=imported">
              <Button variant="outline">{t('View imported leads')}</Button>
            </Link>
            <Link to="/campaigns/new?origin=imported">
              <Button>{t('Call them with AI')}</Button>
            </Link>
            <Button
              variant="ghost"
              onClick={() => {
                setFile(null);
                setPreview(null);
                setResult(null);
              }}
            >
              {t('Import another file')}
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
};
