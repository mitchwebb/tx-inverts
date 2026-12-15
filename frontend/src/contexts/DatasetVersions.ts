import { writable } from 'svelte/store';
import { type DatasetVersion } from '../types/api';

type DatasetName = DatasetVersion['datasetName'];

type DatasetVersionInfo = Omit<DatasetVersion, 'datasetName'>;

export const datasetVersions = writable<Record<
    DatasetName,
    DatasetVersionInfo
> | null>(null);
