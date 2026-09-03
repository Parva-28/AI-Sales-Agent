import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { authAdapter } from '../../services/authAdapter';

export const RequireAuth: React.FC = () => {
  if (!authAdapter.isAuthenticated()) {
    return <Navigate to="/signin" replace />;
  }
  return <Outlet />;
};
