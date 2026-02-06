import axios from 'axios';

export const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
});

export type Instrument = {
  id: number;
  exchange: string;
  symbol: string;
  name: string;
  yf_ticker: string;
};
