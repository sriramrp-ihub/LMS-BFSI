import 'src/global.css';

import { useEffect } from 'react';
import LinearProgress from '@mui/material/LinearProgress';

import { usePathname } from 'src/routes/hooks';
import { useAuth, useAuthActions } from 'src/services/auth/auth.hooks';

import { ThemeProvider } from 'src/theme/theme-provider';

// ----------------------------------------------------------------------

type AppProps = {
  children: React.ReactNode;
};

export default function App({ children }: AppProps) {
  useScrollToTop();
  useAuthBootstrap();

  const { isInitializingAuth } = useAuth();

  // GitHub floating button removed for product branding

  return (
    <ThemeProvider>
      {isInitializingAuth ? <LinearProgress /> : null}
      {children}
    </ThemeProvider>
  );
}

// ----------------------------------------------------------------------

function useScrollToTop() {
  const pathname = usePathname();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return null;
}

function useAuthBootstrap() {
  const { hasInitializedAuth } = useAuth();
  const { initializeAuth } = useAuthActions();

  useEffect(() => {
    if (!hasInitializedAuth) {
      void initializeAuth();
    }
  }, [hasInitializedAuth, initializeAuth]);
}
