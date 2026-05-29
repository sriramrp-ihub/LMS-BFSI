import { CONFIG } from 'src/config-global';

import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';

export default function Page() {
  return (
    <>
      <title>{`Account suspended - ${CONFIG.appName}`}</title>
      <Box sx={{ maxWidth: 680, margin: '0 auto', py: 8, textAlign: 'center' }}>
        <Typography variant="h4" gutterBottom>
          Account suspended
        </Typography>
        <Typography variant="body1" sx={{ color: 'text.secondary' }}>
          Your account has been suspended. If you believe this is a mistake, please contact support.
        </Typography>
      </Box>
    </>
  );
}
