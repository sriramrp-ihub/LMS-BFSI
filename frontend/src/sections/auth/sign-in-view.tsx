import { useState, useCallback } from 'react';

import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import IconButton from '@mui/material/IconButton';
import InputAdornment from '@mui/material/InputAdornment';
import Link from '@mui/material/Link';
import TextField from '@mui/material/TextField';
import Checkbox from '@mui/material/Checkbox';
import FormControlLabel from '@mui/material/FormControlLabel';
import Typography from '@mui/material/Typography';

import { useRouter } from 'src/routes/hooks';
import { useAuthActions, useAuth } from 'src/services/auth/auth.hooks';

import { Iconify } from 'src/components/iconify';

// ----------------------------------------------------------------------

export function SignInView() {
  const router = useRouter();

  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [email, setEmail] = useState('hello@gmail.com');
  const [password, setPassword] = useState('@demo1234');

  const { login, refresh } = useAuthActions();
  const { isLoading } = useAuth();

  const handleSignIn = useCallback(
    async (e?: React.FormEvent) => {
      if (e && typeof e.preventDefault === 'function') e.preventDefault();
      try {
        await login(email, password);
        // after login the store populates user/role via auth.store
        // read role from store via useAuth
        const { role } = (await import('src/services/auth/auth.store')).useAuthStore.getState();
        if (role === 'learner') router.push('/learner');
        else if (role === 'instructor') router.push('/instructor');
        else router.push('/');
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

      <Link variant="body2" color="inherit" sx={{ alignSelf: 'flex-end', mb: 1.5 }}>
        Forgot password?
      </Link>

      <Button
        fullWidth
        size="large"
        type="submit"
        color="inherit"
        variant="contained"
        onClick={handleSignIn}
      >
        Sign in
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
