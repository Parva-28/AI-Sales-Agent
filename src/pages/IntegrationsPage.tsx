import React, { useState } from 'react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { Boxes, Code } from 'lucide-react';
import { COMPLETED_DEMO_CALL } from '../mocks/mockCalls';

export const IntegrationsPage: React.FC = () => {
  const [isModalOpen, setIsModalOpen] = useState(false);

  const integrations = [
    {
      name: 'HubSpot CRM',
      desc: 'Bidirectional sync of qualified leads, call transcripts, and next actions.',
      status: 'Demo Connector Active',
      type: 'CRM'
    },
    {
      name: 'Salesforce Sales Cloud',
      desc: 'Create Opportunities and sync BANT qualification fields automatically.',
      status: 'Available',
      type: 'CRM'
    },
    {
      name: 'Custom Webhooks API',
      desc: 'Real-time JSON payload push to any REST endpoint or Zapier workflow.',
      status: 'Demo Connector Active',
      type: 'Webhooks'
    },
    {
      name: 'Compliant Public Connectors',
      desc: 'Ingest public tech requirement feeds and authorized partner portals.',
      status: 'Demo Connector Active',
      type: 'Sourcing'
    },
    {
      name: 'LinkedIn & X Supported Connectors',
      desc: 'Compliant API integrations scheduled for Enterprise Release.',
      status: 'Roadmap',
      type: 'Roadmap'
    }
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-border-hairline pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-text-primary tracking-tight">
              Integrations & CRM Adapter Matrix
            </h2>
            <Badge variant="evidence" size="sm">Roadmap Labeled</Badge>
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            Supported API connectors, webhook event schema, and CRM sync payloads
          </p>
        </div>

        <Button
          variant="brand"
          size="sm"
          onClick={() => setIsModalOpen(true)}
          leftIcon={<Code className="w-3.5 h-3.5" />}
        >
          View CRM-Ready Payload
        </Button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {integrations.map((item, idx) => (
          <Card key={idx} padding="md" className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="w-9 h-9 rounded-ctrl bg-brand-tint text-brand flex items-center justify-center font-bold shrink-0">
                <Boxes className="w-4 h-4" />
              </div>
              <Badge
                variant={
                  item.status.includes('Active')
                    ? 'success'
                    : item.status === 'Available'
                    ? 'brand'
                    : 'muted'
                }
                size="sm"
              >
                {item.status}
              </Badge>
            </div>

            <div>
              <h3 className="text-sm font-semibold text-text-primary">{item.name}</h3>
              <p className="text-xs text-text-secondary mt-1 leading-relaxed">{item.desc}</p>
            </div>

            <div className="pt-2 border-t border-border-hairline flex items-center justify-between text-xs">
              <span className="text-text-muted">{item.type}</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setIsModalOpen(true)}
                className="text-xs text-brand"
              >
                Test Payload →
              </Button>
            </div>
          </Card>
        ))}
      </div>

      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="CRM-Ready JSON Payload Preview"
        subtitle="Standard webhook output sent when a lead completes AI voice qualification"
      >
        <pre className="p-4 bg-canvas border border-border-hairline rounded-ctrl num-mono text-xs text-text-primary overflow-x-auto">
          {JSON.stringify(COMPLETED_DEMO_CALL.crmPayload, null, 2)}
        </pre>
      </Modal>
    </div>
  );
};
