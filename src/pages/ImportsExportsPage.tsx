import React, { useState } from 'react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { UploadCloud, FileSpreadsheet, Download } from 'lucide-react';

export const ImportsExportsPage: React.FC = () => {
  const [hasUploaded, setHasUploaded] = useState(false);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-border-hairline pb-4">
        <div>
          <h2 className="text-base font-semibold text-text-primary tracking-tight">
            Data Imports & Exports Workspace
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Upload CSV/Excel prospect lists for enrichment & export scored leads
          </p>
        </div>

        <Button variant="outline" size="sm" leftIcon={<Download className="w-3.5 h-3.5" />} className="text-xs">
          Download CSV Template
        </Button>
      </div>

      {/* CSV Upload Area */}
      <Card padding="lg" className="text-center space-y-4 border-dashed border-2 border-border-hairline bg-canvas">
        <div className="w-12 h-12 rounded-full bg-surface border border-border-hairline text-brand flex items-center justify-center mx-auto shadow-xs">
          <UploadCloud className="w-6 h-6" />
        </div>
        <div>
          <h3 className="text-sm font-semibold text-text-primary">
            Drag & drop prospect CSV or Excel file
          </h3>
          <p className="text-xs text-text-muted mt-0.5">
            Supported columns: Prospect Name, Company, Website, Requirement Snippet, Source URL
          </p>
        </div>

        <Button
          variant="brand"
          size="md"
          onClick={() => setHasUploaded(true)}
          leftIcon={<FileSpreadsheet className="w-4 h-4" />}
        >
          Simulate Upload (50 Leads CSV)
        </Button>
      </Card>

      {/* Mock Import Results */}
      {hasUploaded && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3 p-4 bg-surface border border-border-hairline rounded-card text-xs">
            <div>
              <span className="text-text-muted block text-[11px]">Rows Uploaded</span>
              <span className="num-mono font-bold text-base text-text-primary">50</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Valid Records</span>
              <span className="num-mono font-bold text-base text-success">46</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Duplicates</span>
              <span className="num-mono font-bold text-base text-warning">3</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Incomplete</span>
              <span className="num-mono font-bold text-base text-danger">1</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Ready for Enrichment</span>
              <span className="num-mono font-bold text-base text-evidence">42</span>
            </div>
          </div>

          <div className="p-4 bg-surface border border-border-hairline rounded-card space-y-3">
            <h3 className="text-xs font-semibold text-text-primary">Column Mapping Results</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
              <div className="p-2 bg-canvas rounded-ctrl border border-border-hairline">
                <span className="text-text-muted block text-[10px]">Prospect Name</span>
                <span className="font-semibold text-text-primary">Mapped → Full Name</span>
              </div>
              <div className="p-2 bg-canvas rounded-ctrl border border-border-hairline">
                <span className="text-text-muted block text-[10px]">Company Name</span>
                <span className="font-semibold text-text-primary">Mapped → Org Name</span>
              </div>
              <div className="p-2 bg-canvas rounded-ctrl border border-border-hairline">
                <span className="text-text-muted block text-[10px]">Requirement Text</span>
                <span className="font-semibold text-text-primary">Mapped → Post Snippet</span>
              </div>
              <div className="p-2 bg-canvas rounded-ctrl border border-border-hairline">
                <span className="text-text-muted block text-[10px]">Email</span>
                <span className="font-semibold text-text-primary">Mapped → Contact Email</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
