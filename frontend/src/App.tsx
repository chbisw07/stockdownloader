import { useEffect, useMemo, useState } from 'react';
import { HelpDialog } from './components/HelpDialog';
import {
  Alert,
  AppBar,
  Autocomplete,
  Box,
  Button,
  Container,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  Toolbar,
  Tooltip,
  Typography,
  Paper,
} from '@mui/material';
import dayjs, { Dayjs } from 'dayjs';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { DateTimePicker } from '@mui/x-date-pickers/DateTimePicker';
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs';
import { api, type Instrument } from './api';
import { CandleChart, type Candle } from './components/CandleChart';

const INTERVALS = [
  { value: '1m', label: '1 minute' },
  { value: '5m', label: '5 minutes' },
  { value: '15m', label: '15 minutes' },
  { value: '30m', label: '30 minutes' },
  { value: '1h', label: '1 hour' },
  { value: '1d', label: '1 day' },
];

function formatIst(dt: Dayjs) {
  // Backend parses as IST when no tz is provided.
  return dt.format('YYYY-MM-DD HH:mm');
}

export default function App() {
  const [exchange, setExchange] = useState<'NSE' | 'BSE'>('NSE');
  const [query, setQuery] = useState('');
  const [options, setOptions] = useState<Instrument[]>([]);
  const [selected, setSelected] = useState<Instrument | null>(null);

  const [interval, setInterval] = useState('1d');

  const [start, setStart] = useState<Dayjs>(() => dayjs().subtract(2, 'year').startOf('day'));
  const [end, setEnd] = useState<Dayjs | null>(null); // default today exclusive

  const [candles, setCandles] = useState<Candle[]>([]);

  const [status, setStatus] = useState<{ kind: 'info' | 'error' | 'success'; message: string } | null>(
    null,
  );
  const [helpOpen, setHelpOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  const symbolOrName = useMemo(() => {
    return selected?.symbol ?? query;
  }, [selected, query]);

  useEffect(() => {
    const t = setTimeout(async () => {
      const q = query.trim();
      if (q.length < 1) {
        setOptions([]);
        return;
      }
      try {
        const res = await api.get('/api/instruments/search', {
          params: { q, exchange, limit: 20 },
        });
        setOptions(res.data.items as Instrument[]);
      } catch (e) {
        // ignore
      }
    }, 250);
    return () => clearTimeout(t);
  }, [query, exchange]);

  async function refreshNseList() {
    setStatus({ kind: 'info', message: 'Refreshing NSE instrument list…' });
    try {
      const res = await api.post('/api/instruments/refresh', null, { params: { exchange: 'NSE' } });
      if (res.data.ok) setStatus({ kind: 'success', message: `NSE list refreshed (${res.data.upserted} rows).` });
      else setStatus({ kind: 'error', message: res.data.message ?? 'Refresh failed' });
    } catch (e: any) {
      setStatus({ kind: 'error', message: e?.message ?? 'Refresh failed' });
    }
  }

  async function loadChart() {
    const s = symbolOrName.trim();
    if (!s) {
      setStatus({ kind: 'error', message: 'Enter a symbol or company name.' });
      return;
    }

    setLoading(true);
    setStatus({ kind: 'info', message: 'Loading chart…' });

    try {
      const params: any = {
        symbol_or_name: s,
        exchange,
        interval,
        start: interval === '1d' ? start.format('YYYY-MM-DD') : formatIst(start),
      };
      if (end) params.end = interval === '1d' ? end.format('YYYY-MM-DD') : formatIst(end);

      const res = await api.get('/api/download/candles', { params });
      setCandles(res.data.candles as Candle[]);
      setStatus({ kind: 'success', message: 'Chart loaded.' });
    } catch (e: any) {
      setStatus({ kind: 'error', message: e?.message ?? 'Chart load failed' });
    } finally {
      setLoading(false);
    }
  }

  async function downloadCsv() {
    const s = symbolOrName.trim();
    if (!s) {
      setStatus({ kind: 'error', message: 'Enter a symbol or company name.' });
      return;
    }

    setLoading(true);
    setStatus({ kind: 'info', message: 'Preparing CSV… (may take a bit on first download)' });

    try {
      const params: any = {
        symbol_or_name: s,
        exchange,
        interval,
        start: interval === '1d' ? start.format('YYYY-MM-DD') : formatIst(start),
      };
      if (end) params.end = interval === '1d' ? end.format('YYYY-MM-DD') : formatIst(end);

      const res = await api.get('/api/download/csv', {
        params,
        responseType: 'blob',
      });

      const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;

      const disposition = res.headers['content-disposition'] as string | undefined;
      const match = disposition?.match(/filename="([^"]+)"/);
      a.download = match?.[1] ?? `${s}_${exchange}_${interval}.csv`;
      a.click();

      URL.revokeObjectURL(url);
      setStatus({ kind: 'success', message: 'Downloaded.' });
    } catch (e: any) {
      const msg = e?.response?.data ? 'Download failed (see backend)' : e?.message ?? 'Download failed';
      setStatus({ kind: 'error', message: msg });
    } finally {
      setLoading(false);
    }
  }

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: '#fafafa' }}>
      <AppBar position="static" elevation={0}>
        <Toolbar>
          <Typography variant="h6" sx={{ flexGrow: 1 }}>
            Stock Downloader (NSE/BSE)
          </Typography>
          <Button color="inherit" onClick={() => setHelpOpen(true)}>
            Help
          </Button>
          <Button color="inherit" onClick={refreshNseList}>
            Refresh NSE List
          </Button>
        </Toolbar>
      </AppBar>

      <HelpDialog open={helpOpen} onClose={() => setHelpOpen(false)} />

      <Container maxWidth="md" sx={{ py: 4 }}>
        <Stack spacing={2}>
          <Typography variant="h5">Download historical data as CSV</Typography>

          {status && <Alert severity={status.kind}>{status.message}</Alert>}

          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <FormControl fullWidth>
              <InputLabel id="exchange-label">Exchange</InputLabel>
              <Select
                labelId="exchange-label"
                label="Exchange"
                value={exchange}
                onChange={(e) => setExchange(e.target.value as any)}
              >
                <MenuItem value="NSE">NSE (default)</MenuItem>
                <MenuItem value="BSE">BSE</MenuItem>
              </Select>
            </FormControl>

            <FormControl fullWidth>
              <InputLabel id="interval-label">Timeframe</InputLabel>
              <Select
                labelId="interval-label"
                label="Timeframe"
                value={interval}
                onChange={(e) => setInterval(e.target.value)}
              >
                {INTERVALS.map((x) => (
                  <MenuItem key={x.value} value={x.value}>
                    {x.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Stack>

          <Tooltip title="Type a symbol (e.g. HAL) or part of a company name. Suggestions come from the local NSE symbol directory.">
            <Autocomplete
              options={options}
              value={selected}
              onChange={(_, v) => setSelected(v)}
              getOptionLabel={(o) => `${o.symbol} — ${o.name}`}
              filterOptions={(x) => x}
              onInputChange={(_, v) => {
                setQuery(v);
                setSelected(null);
              }}
              renderInput={(params) => (
                <TextField {...params} label="Symbol / Company" placeholder="HAL or Hindustan" fullWidth />
              )}
            />
          </Tooltip>

          <LocalizationProvider dateAdapter={AdapterDayjs}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <Tooltip title="Start in IST.">
                <Box sx={{ flex: 1 }}>
                  {interval === '1d' ? (
                    <DatePicker
                      label="Start (IST date)"
                      value={start}
                      onChange={(v) => v && setStart(v)}
                      slotProps={{ textField: { fullWidth: true, helperText: 'Trading days will be normalized' } }}
                    />
                  ) : (
                    <DateTimePicker
                      label="Start (IST date/time)"
                      value={start}
                      onChange={(v) => v && setStart(v)}
                      slotProps={{ textField: { fullWidth: true, helperText: 'Example: 2024-01-01 09:15' } }}
                    />
                  )}
                </Box>
              </Tooltip>

              <Tooltip title="End is optional. If blank, backend defaults to today (exclusive) in IST.">
                <Box sx={{ flex: 1 }}>
                  {interval === '1d' ? (
                    <DatePicker
                      label="End (optional, IST date)"
                      value={end}
                      onChange={(v) => setEnd(v)}
                      slotProps={{ textField: { fullWidth: true, helperText: 'Leave blank for today (exclusive)' } }}
                    />
                  ) : (
                    <DateTimePicker
                      label="End (optional, IST date/time)"
                      value={end}
                      onChange={(v) => setEnd(v)}
                      slotProps={{ textField: { fullWidth: true, helperText: 'Leave blank for today (exclusive)' } }}
                    />
                  )}
                </Box>
              </Tooltip>
            </Stack>
          </LocalizationProvider>

          <Alert severity="info">
            Normalization: output is aligned to NSE trading calendar in IST. Missing days/bars are forward-filled with
            Volume=0.
          </Alert>

          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <Button variant="outlined" size="large" disabled={loading} onClick={loadChart}>
              Load Chart
            </Button>
            <Button variant="contained" size="large" disabled={loading} onClick={downloadCsv}>
              Download CSV
            </Button>
          </Stack>

          <Paper variant="outlined" sx={{ p: 2 }}>
            <Typography variant="subtitle1" sx={{ mb: 1 }}>
              Chart (TradingView Lightweight Charts)
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Shows normalized candles for the selected parameters (IST, NSE calendar). Volume=0 indicates filled bars.
            </Typography>
            <CandleChart candles={candles} />
          </Paper>

          <Typography variant="body2" color="text.secondary">
            Note: Yahoo Finance intraday history depth is limited (e.g. 1m/5m may not allow long lookbacks). The app
            will cache what it downloads in SQLite and reuse it on future requests.
          </Typography>
        </Stack>
      </Container>
    </Box>
  );
}
