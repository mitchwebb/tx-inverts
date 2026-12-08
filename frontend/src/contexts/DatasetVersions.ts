import { writable } from 'svelte/store';

export type DatasetKey = string;

export type DatasetInfo = {
    datasetTitle: string;
};

export const dataset = writable<Record<DatasetKey, DatasetInfo> | null>(null);
