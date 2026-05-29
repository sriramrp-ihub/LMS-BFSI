import { CONFIG } from 'src/config-global';

import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import TextField from '@mui/material/TextField';
import Button from '@mui/material/Button';

export default function Page() {
  return (
    <>
      <title>{`Forgot password - ${CONFIG.appName}`}</title>
      <Box sx={{ maxWidth: 480, margin: '0 auto', py: 8 }}>
        <Typography variant="h5" gutterBottom>
          Forgot your password?
        </Typography>
        <Typography variant="body2" sx={{ color: 'text.secondary', mb: 3 }}>
          Enter your email and we'll send a link to reset your password.
        </Typography>
        <TextField fullWidth label="Email address" sx={{ mb: 2 }} />
        <Button variant="contained">Send reset email</Button>
      </Box>
    </>
  );
}
