// Store for metadata relevant to in-use data (DOIs, dates retrieved, etc.)
import { writable } from 'svelte/store';

type DBMetaType = {
    occurrences_doi: string | null;
    occurrences_date: string | null;
    backbone_doi: string | null;
    backbone_date: string | null;
};

export const dBMeta = writable<DBMetaType | null>(null);
