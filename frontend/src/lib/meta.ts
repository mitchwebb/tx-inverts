import { datasetVersions } from '../contexts/DatasetVersions';
import { api } from './client';

// Logic for loading dataset versions into browser
export async function loadDatasetVersions() {
    try {
        const { data, error } = await api.GET(
            '/versions/get_dataset_versions',
            {}
        );
        if (error) throw new Error(JSON.stringify(error.detail));
        if (data) {
            const keyedByName = Object.fromEntries(
                data.map(({ datasetName, ...info }) => [datasetName, info])
            );
            datasetVersions.set(keyedByName);
        }
        return;
    } catch (error) {
        console.error(error);
        return null;
    }
}
