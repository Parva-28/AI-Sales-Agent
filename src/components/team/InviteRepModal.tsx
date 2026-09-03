import React, { useState } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { UserPlus } from 'lucide-react';
import type { TeamMember } from '../../types';
import { apiAdapter } from '../../services/apiAdapter';

export interface InviteRepModalProps {
  isOpen: boolean;
  onClose: () => void;
  onInvited: (member: TeamMember) => void;
}

export const InviteRepModal: React.FC<InviteRepModalProps> = ({ isOpen, onClose, onInvited }) => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleClose = () => {
    setName('');
    setEmail('');
    onClose();
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.trim()) return;
    setIsSubmitting(true);
    try {
      const member = await apiAdapter.inviteTeamMember({ name: name.trim(), email: email.trim() });
      onInvited(member);
      handleClose();
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title="Invite a Sales Rep"
      subtitle="They'll get access to the leads and campaigns you assign them"
      maxWidth="max-w-md"
    >
      <form onSubmit={handleSubmit} className="space-y-4 text-xs">
        <div>
          <label className="block font-semibold text-text-primary mb-1">Full Name</label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            placeholder="e.g. Taylor Morgan"
            className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
          />
        </div>
        <div>
          <label className="block font-semibold text-text-primary mb-1">Work Email</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            placeholder="taylor@yourcompany.com"
            className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
          />
        </div>
        <div className="flex items-center justify-end gap-2 pt-2">
          <Button type="button" variant="outline" size="sm" onClick={handleClose}>
            Cancel
          </Button>
          <Button type="submit" variant="brand" size="sm" isLoading={isSubmitting} leftIcon={<UserPlus className="w-3.5 h-3.5" />}>
            Send Invite
          </Button>
        </div>
      </form>
    </Modal>
  );
};
