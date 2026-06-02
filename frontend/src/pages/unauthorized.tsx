import { CONFIG } from 'src/config-global';

import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import { useRouter } from 'src/routes/hooks';

export default function Page() {
  const router = useRouter();
  return (
    <>
      <title>{`Unauthorized - ${CONFIG.appName}`}</title>
      <Box sx={{ maxWidth: 680, margin: '0 auto', py: 8, textAlign: 'center' }}>
        <Typography variant="h4" gutterBottom>
          Unauthorized
        </Typography>
        <Typography variant="body1" sx={{ color: 'text.secondary', mb: 3 }}>
          You do not have permission to access this resource.
        </Typography>
        <Button variant="contained" onClick={() => router.push('/')}>Go home</Button>
      </Box>
    </>
  );
}
