import { writable } from 'svelte/store';
import type { DatasourceMap } from '../types/api';

export const datasourceTitles = writable<DatasourceMap | null>(null);
