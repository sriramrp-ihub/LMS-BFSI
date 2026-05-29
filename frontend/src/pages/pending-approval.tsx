import { CONFIG } from 'src/config-global';

import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';

export default function Page() {
  return (
    <>
      <title>{`Pending approval - ${CONFIG.appName}`}</title>
      <Box sx={{ maxWidth: 680, margin: '0 auto', py: 8, textAlign: 'center' }}>
        <Typography variant="h4" gutterBottom>
          Pending approval
        </Typography>
        <Typography variant="body1" sx={{ color: 'text.secondary' }}>
          Your account is pending administrative approval. You'll be notified when it's approved.
        </Typography>
      </Box>
    </>
  );
}
