import { Navigate, Outlet } from 'react-router';

import Box from '@mui/material/Box';
import LinearProgress from '@mui/material/LinearProgress';

import { useAuth } from 'src/services/auth/auth.hooks';

import { getRoleHomePath } from './RoleRoute';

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

export function PublicRoute() {
  const { isAuthenticated, role, isInitializingAuth, hasInitializedAuth } = useAuth();

  if (!hasInitializedAuth || isInitializingAuth || (isAuthenticated && !role)) {
    return <LoadingState />;
  }

  if (isAuthenticated && role) {
    return <Navigate to={getRoleHomePath(role)} replace />;
  }

  return <Outlet />;
}