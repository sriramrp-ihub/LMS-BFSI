import { CONFIG } from 'src/config-global';

import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';

export default function Page() {
  return (
    <>
      <title>{`Verify email - ${CONFIG.appName}`}</title>
      <Box sx={{ maxWidth: 680, margin: '0 auto', py: 8, textAlign: 'center' }}>
        <Typography variant="h4" gutterBottom>
          Verify your email
        </Typography>
        <Typography variant="body1" sx={{ color: 'text.secondary' }}>
          We've sent a verification link to your email address. Please follow the link to verify your account.
        </Typography>
      </Box>
    </>
  );
}
