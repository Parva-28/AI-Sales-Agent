import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { apiAdapter } from '../../services/apiAdapter';
import { Play, RotateCcw, Compass, PhoneCall, CheckCircle2, UserCheck } from 'lucide-react';

export interface ScenarioControllerModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const ScenarioControllerModal: React.FC<ScenarioControllerModalProps> = ({
  isOpen,
  onClose
}) => {
  const navigate = useNavigate();

  const scenarios = [
    {
      id: 'reset',
      title: 'Reset Demo State',
      desc: 'Clear localStorage and restore initial seeded dataset',
      icon: RotateCcw,
      action: () => {
        apiAdapter.resetDemo();
        onClose();
        window.location.href = '/dashboard';
      }
    },
    {
      id: 'onboarding',
      title: '1. Onboarding Wizard',
      desc: 'Jump to 5-step workspace setup for SharePoint/M365 agency',
      icon: UserCheck,
      action: () => {
        onClose();
        navigate('/onboarding');
      }
    },
    {
      id: 'discover',
      title: '2. Run Discovery Search',
      desc: 'Jump to Discovery screen ready to run 5-second deterministic scan',
      icon: Compass,
      action: () => {
        onClose();
        navigate('/discover');
      }
    },
    {
      id: 'ranked_leads',
      title: '3. Lead Profile & Score Drawer (Elena Carter)',
      desc: 'Inspect top lead Northstar Operations (92/100) & score ring animation',
      icon: CheckCircle2,
      action: () => {
        onClose();
        navigate('/leads/lead_001');
      }
    },
    {
      id: 'voice_call',
      title: '4. Start Voice Call Simulation',
      desc: 'Launch voice agent simulator with live transcript & objection handling',
      icon: PhoneCall,
      action: () => {
        onClose();
        navigate('/campaigns');
      }
    },
    {
      id: 'completed_call',
      title: '5. Completed Call Outcome',
      desc: 'View call outcome, qualification summary, CRM payload & next-best action',
      icon: Play,
      action: () => {
        onClose();
        navigate('/calls/call_001');
      }
    }
  ];

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Demo Scenario Controller"
      subtitle="Instantly jump to any stage of the Hackathon Golden Path for recording or judging"
      maxWidth="max-w-xl"
    >
      <div className="space-y-3">
        {scenarios.map((sc) => {
          const Icon = sc.icon;
          return (
            <div
              key={sc.id}
              onClick={sc.action}
              className="p-3.5 bg-surface border border-border-hairline rounded-card hover:border-brand hover:bg-brand-tint/30 transition-all cursor-pointer flex items-center justify-between group"
            >
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-ctrl bg-brand-tint text-brand flex items-center justify-center shrink-0 group-hover:bg-brand group-hover:text-white transition-colors">
                  <Icon className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-semibold text-text-primary group-hover:text-brand transition-colors">
                    {sc.title}
                  </h4>
                  <p className="text-[11px] text-text-secondary mt-0.5">{sc.desc}</p>
                </div>
              </div>
              <Button variant="ghost" size="sm" className="text-xs shrink-0">
                Jump
              </Button>
            </div>
          );
        })}
      </div>
    </Modal>
  );
};
