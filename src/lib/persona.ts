import { useAuth } from './auth';
import type { Availability, Engagement, Lead, MatchStatus } from './types';

export type Persona = 'individual' | 'company' | 'admin';

/**
 * The product has three interfaces. Individuals look for work and are represented
 * by their own AI agent; companies look for people and for leads; platform admins
 * get their own console. Screens read this instead of checking the raw account type.
 */
export function usePersona() {
  const { tenant, user } = useAuth();
  const individual = tenant?.accountType === 'individual';
  const isAdmin = user?.role === 'platform_admin';
  const persona: Persona = individual ? 'individual' : 'company';
  const noun = (n: number) => (individual ? (n === 1 ? 'opportunity' : 'opportunities') : n === 1 ? 'lead' : 'leads');
  return { individual, company: !individual, isAdmin, persona, noun };
}

export const OPPORTUNITY_LABELS: Record<NonNullable<Lead['opportunityType']>, string> = {
  tender: 'Tender',
  project: 'Freelance project',
  job: 'Job / contract role',
  post: 'Public post'
};

export const AVAILABILITY_LABELS: Record<Availability, string> = {
  available: 'Available now',
  open: 'Open to offers',
  unavailable: 'Not looking'
};

export const ENGAGEMENT_LABELS: Record<Engagement, string> = {
  full_time: 'Full-time',
  part_time: 'Part-time',
  contract: 'Contract',
  freelance: 'Freelance'
};

export const MATCH_STATUS_LABELS: Record<MatchStatus, string> = {
  new: 'New',
  agent_talked: 'Agent spoke',
  meeting_proposed: 'Meeting proposed',
  meeting_confirmed: 'Meeting confirmed',
  declined: 'Declined',
  closed: 'Closed'
};
