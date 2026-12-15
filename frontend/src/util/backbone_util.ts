import type { TaxonomicRank } from '../types/api';
import { RANK_ORDER } from '../types/taxa';

export function sortRankOrder(rankArray: TaxonomicRank[]) {
    rankArray.sort((a, b) => RANK_ORDER.indexOf(a) - RANK_ORDER.indexOf(b));
    return rankArray;
}
