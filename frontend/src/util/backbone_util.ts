import { TAXON_RANK_ORDER, type TaxonomicRank } from '../types/api';

export function sortRankOrder(rankArray: TaxonomicRank[]) {
    rankArray.sort(
        (a, b) => TAXON_RANK_ORDER.indexOf(a) - TAXON_RANK_ORDER.indexOf(b)
    );
    return rankArray;
}
