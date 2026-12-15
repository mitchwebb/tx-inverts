# Taxa-related constants
from enum import StrEnum


class TaxonomicRank(StrEnum):
    KINGDOM = 'kingdom'
    PHYLUM = 'phylum'
    SUBPHYLUM = 'subphylum'
    SUPERCLASS = 'superclass'
    CLASS = 'class'
    SUBCLASS = 'subclass'
    INFRACLASS = 'infraclass'
    SUBTERCLASS = 'subterclass'
    SUPERORDER = 'superorder'
    ORDER = 'order'
    SUBORDER = 'suborder'
    INFRAORDER = 'infraorder'
    PARVORDER = 'parvorder'
    NANOORDER = 'nanorder'
    SERIES_ZOOLOGY = 'series zoology'
    SECTION_ZOOLOGY = 'section zoology'
    SUBSECTION_ZOOLOGY = 'subsection zoology'
    SUPERFAMILY = 'superfamily'
    EPIFAMILY = 'epifamily'
    FAMILY = 'family'
    SUBFAMILY = 'subfamily'
    SUPERTRIBE = 'supertribe'
    TRIBE = 'tribe'
    SUBTRIBE = 'subtribe'
    INFRATRIBE = 'infratribe'
    GENUS = 'genus'
    SUBGENUS = 'subgenus'
    SPECIES = 'species'
    SUBSPECIES = 'subspecies'
    VARIETY = 'variety'
    FORM = 'form'


TAXON_RANK_ORDER = tuple(TaxonomicRank)
