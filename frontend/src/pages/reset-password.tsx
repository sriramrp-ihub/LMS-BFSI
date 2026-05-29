import { CONFIG } from 'src/config-global';

import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import TextField from '@mui/material/TextField';
import Button from '@mui/material/Button';

export default function Page() {
  return (
    <>
      <title>{`Reset password - ${CONFIG.appName}`}</title>
      <Box sx={{ maxWidth: 480, margin: '0 auto', py: 8 }}>
        <Typography variant="h5" gutterBottom>
          Reset password
        </Typography>
        <Typography variant="body2" sx={{ color: 'text.secondary', mb: 3 }}>
          Enter a new password for your account.
        </Typography>
        <TextField fullWidth label="New password" type="password" sx={{ mb: 2 }} />
        <TextField fullWidth label="Confirm password" type="password" sx={{ mb: 2 }} />
        <Button variant="contained">Reset password</Button>
      </Box>
    </>
  );
}
