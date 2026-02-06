import {
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Button,
  Typography,
  Stack,
  Divider,
} from '@mui/material';

export function HelpDialog(props: { open: boolean; onClose: () => void }) {
  const { open, onClose } = props;

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Help: controls & normalization</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <Typography variant="subtitle1">Timezone</Typography>
          <Typography variant="body2" color="text.secondary">
            All inputs and output timestamps are treated as IST (Asia/Kolkata). End date defaults to “today
            (exclusive)” in IST.
          </Typography>

          <Divider />

          <Typography variant="subtitle1">Normalization (NSE calendar)</Typography>
          <Typography variant="body2" color="text.secondary">
            The exported CSV is aligned to the NSE trading calendar:
            <ul>
              <li>Daily (1d): rows are labeled at market open (09:15 IST) for each trading day.</li>
              <li>Intraday: rows are generated within NSE market hours at the selected interval.</li>
              <li>
                Missing bars/days are forward-filled using the last known price, and <b>Volume is set to 0</b> for
                filled rows.
              </li>
            </ul>
          </Typography>

          <Divider />

          <Typography variant="subtitle1">Caching</Typography>
          <Typography variant="body2" color="text.secondary">
            Downloads are cached in local SQLite per (instrument, interval). Future requests reuse cached data and only
            fetch missing ranges.
          </Typography>

          <Divider />

          <Typography variant="subtitle1">Yahoo Finance limitations</Typography>
          <Typography variant="body2" color="text.secondary">
            Intraday history depth is limited for small intervals (e.g. 1m/5m). If a request exceeds what Yahoo
            provides, the CSV may contain filled rows with Volume=0 where source data is unavailable.
          </Typography>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
}
