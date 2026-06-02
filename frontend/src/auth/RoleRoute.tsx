import { Navigate, Outlet } from 'react-router';

import Box from '@mui/material/Box';
import LinearProgress from '@mui/material/LinearProgress';

import { useAuth } from 'src/services/auth/auth.hooks';

type RoleRouteProps = {
  allowedRoles: string[];
};

function LoadingState() {
  return (
    <Box
      sx={{
        display: 'flex',
        flex: '1 1 auto',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '40vh',
      }}
    >
      <LinearProgress sx={{ width: 1, maxWidth: 320 }} />
    </Box>
  );
}

function normalizeRole(role: string | null | undefined) {
  return role?.trim().toUpperCase() ?? null;
}

export function getRoleHomePath(role: string | null | undefined) {
  const normalizedRole = normalizeRole(role);

  switch (normalizedRole) {
    case 'INSTRUCTOR':
      return '/instructor';
    case 'ADMIN':
      return '/admin';
    case 'LEARNER':
    default:
      return '/learner';
  }
}

export function RoleHomeRedirect() {
  const { isAuthenticated, role, isInitializingAuth, hasInitializedAuth } = useAuth();

  if (!hasInitializedAuth || isInitializingAuth || (isAuthenticated && !role)) {
    return <LoadingState />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/sign-in" replace />;
  }

  return <Navigate to={getRoleHomePath(role)} replace />;
}

export function RoleRoute({ allowedRoles }: RoleRouteProps) {
  const { isAuthenticated, role, isInitializingAuth, hasInitializedAuth } = useAuth();

  if (!hasInitializedAuth || isInitializingAuth || (isAuthenticated && !role)) {
    return <LoadingState />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/sign-in" replace />;
  }

  const normalizedRole = normalizeRole(role);
  const normalizedAllowedRoles = allowedRoles.map((allowedRole) => allowedRole.trim().toUpperCase());

  if (!normalizedRole || !normalizedAllowedRoles.includes(normalizedRole)) {
    return <Navigate to="/unauthorized" replace />;
  }

  return <Outlet />;
}