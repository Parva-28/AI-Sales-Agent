import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { authAdapter } from '../../services/authAdapter';
import type { UserRole } from '../../types';

export interface RequireRoleProps {
  allowedRoles: UserRole[];
}

export const RequireRole: React.FC<RequireRoleProps> = ({ allowedRoles }) => {
  const role = authAdapter.getRole();
  if (!role || !allowedRoles.includes(role)) {
    return <Navigate to="/dashboard" replace />;
  }
  return <Outlet />;
};
