import { useState, useCallback } from 'react';

import {
  Alert,
  Box,
  Button,
  Checkbox,
  FormControlLabel,
  IconButton,
  InputAdornment,
  Link,
  TextField,
  Typography,
} from '@mui/material';

import { useRouter } from '../../routes/hooks';
import { useAuthStore } from '../../services/auth/auth.store';
import { useAuthActions, useAuth } from '../../services/auth/auth.hooks';
import { getRoleHomePath } from '../../auth/RoleRoute';

import { Iconify } from '../../components/iconify';

// ----------------------------------------------------------------------

export function SignInView() {
  const router = useRouter();

  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [email, setEmail] = useState('hello@gmail.com');
  const [password, setPassword] = useState('@demo1234');

  const { login, clearAuthMessage } = useAuthActions();
  const { isLoading, isInitializingAuth, authMessage } = useAuth();

  const handleSignIn = useCallback(
    async (e?: React.FormEvent) => {
      if (e && typeof e.preventDefault === 'function') e.preventDefault();
      try {
        await login(email, password);
        router.push(getRoleHomePath(useAuthStore.getState().role));
      } catch (err: any) {
        window.alert(err?.message || 'Sign in failed');
      }
    },
    [email, password, login, router]
  );

  const renderForm = (
    <Box
      sx={{
        display: 'flex',
        alignItems: 'flex-end',
        flexDirection: 'column',
      }}
    >
      {/* Role selector removed: SignIn uses Email + Password only */}
      <TextField
        fullWidth
        name="email"
        label="Email address"
        value={email}
        onChange={(e) => setEmail((e.target as HTMLInputElement).value)}
        sx={{ mb: 3 }}
        slotProps={{
          inputLabel: { shrink: true },
        }}
      />

      <TextField
        fullWidth
        name="password"
        label="Password"
        value={password}
        onChange={(e) => setPassword((e.target as HTMLInputElement).value)}
        type={showPassword ? 'text' : 'password'}
        slotProps={{
          inputLabel: { shrink: true },
          input: {
            endAdornment: (
              <InputAdornment position="end">
                <IconButton onClick={() => setShowPassword(!showPassword)} edge="end">
                  <Iconify icon={showPassword ? 'solar:eye-bold' : 'solar:eye-closed-bold'} />
                </IconButton>
              </InputAdornment>
            ),
          },
        }}
        sx={{ mb: 3 }}
      />

      <FormControlLabel
        control={<Checkbox checked={rememberMe} onChange={(e) => setRememberMe(e.target.checked)} />}
        label="Remember me"
        sx={{ alignSelf: 'flex-start', mb: 1.5 }}
      />

      <Link variant="body2" color="inherit" sx={{ alignSelf: 'flex-end', mb: 1.5 }} onClick={() => router.push('/forgot-password')}>
        Forgot password?
      </Link>

      <Button
        fullWidth
        size="large"
        type="submit"
        color="inherit"
        variant="contained"
        onClick={handleSignIn}
        disabled={isLoading || isInitializingAuth}
      >
        {isLoading ? 'Signing in...' : 'Sign in'}
      </Button>
    </Box>
  );

  return (
    <>
      <Box
        sx={{
          gap: 1.5,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          mb: 5,
        }}
      >
        <Typography variant="h5">Sign in</Typography>
        {authMessage ? (
          <Alert severity="warning" sx={{ width: 1 }} onClose={() => clearAuthMessage()}>
            {authMessage}
          </Alert>
        ) : null}
        <Typography
          variant="body2"
          sx={{
            color: 'text.secondary',
          }}
        >
          Don’t have an account?
            <Link variant="subtitle2" sx={{ ml: 0.5 }} onClick={() => router.push('/sign-up')}>
              Get started
            </Link>
        </Typography>
      </Box>
      {renderForm}
      {/* OAuth buttons removed per request */}
    </>
  );
}
