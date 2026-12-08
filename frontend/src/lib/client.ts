// Client for fastapi-fetch
import createClient from 'openapi-fetch';
import type { paths } from '../types/schema';

export const api = createClient<paths>({ baseUrl: '/server' });
