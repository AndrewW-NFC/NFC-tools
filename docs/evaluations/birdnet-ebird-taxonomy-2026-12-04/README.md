# Final BirdNET 3.0 taxonomy compatibility — December 4, 2026

This is a label/export compatibility audit, not a flight-call accuracy study.
I compared the final acoustic labels used by `birdnet==1.6.0` with eBird's
2026 English taxonomy. The BirdNET source is the official
[Zenodo labels CSV](https://zenodo.org/records/24362980/files/BirdNET+_V3.0_Global_12K_Labels.csv),
verified against SHA-256 `88d976477fac81127ac8ac4c215c37749d0a6537944112ea606d321317cb7640`
from the [library's v1.6.0 source](https://github.com/birdnet-team/birdnet/blob/v1.6.0/src/birdnet/acoustic/models/v3_0/model.py).
Underscores in names become spaces, matching that library's label generator.
The final acoustic CSV carries its own names and taxon groups; the preview's
separate geographic taxonomy is not used to classify these acoustic labels.

The [eBird CSV](https://api.ebird.org/v2/ref/taxonomy/ebird?fmt=csv&locale=en)
was retrieved on December 4, 2026; the versions endpoint reported 2026 as latest.
Its SHA-256 is `71999365e2a0433ea0403cb985cad9b4c0e99179a3bc13d88c9198108fe6093a`.

| Final model labels | Count |
| --- | ---: |
| All classes | 11,725 |
| Bird labels accepted by unique exact scientific-name match | 9,777 |
| Bird labels requiring review | 11 |
| Non-bird labels excluded from eBird uploads | 1,937 |

Compared with the preview crosswalk, 987 scientific names are new and 205
shared scientific names have changed common names. The refreshed crosswalk
also retains all 822 preview-only entries unchanged for regeneration of old
exports. Across the resulting 12,547 entries, 9,960 map, 282 require review,
and 2,305 are non-birds. Retaining old names does not authorize mixing analysis
results from different model releases.

## Mapping decisions

Only a unique exact scientific-name match is accepted. Differences in common
names are categorized as capitalization, punctuation/spacing, or other naming
changes. A common-name or embedded eBird-code match is only a review candidate;
no fuzzy matching or automatic synonym/split/lump decisions were added.
Non-bird status comes from the final labels' `taxon_group` being other than
`Aves`. Previous preview-only entries retain the evidence in the November audit.

The 11 final bird labels requiring review are:

- Chloephaga melanoptera — Andean Goose
- Cyanocorax coeruleus — Azure Jay
- Icterus bullockiorum — Bullock's Oriole
- Molothrus armenti — Bronze-brown Cowbird
- Neochen jubata — Orinoco Goose
- Pica nuttallii — Yellow-billed Magpie
- Poospizopsis hypocondria — Rufous-sided Warbling Finch
- Ramphocelus bresilia — Brazilian Tanager
- Sphenopsis ochracea — Western Hemispingus
- Sphenopsis piurae — Piura Hemispingus
- Sylviorthorhynchus desmurii — Des Murs's Wiretail

Eight have common-name candidates and three are unresolved. Names such as
Grey-cheeked Thrush and Common Starling map through their scientific names;
NFC Tools does not rely on the Analyzer's Species Code column for eBird identity.
Human (`Homo sapiens`), vehicle horns, and other non-birds remain reviewable
but are excluded from eBird uploads.

## Sensitivity groups

All six final winter-finch labels are covered by the existing scientific-name
policy: Pine Siskin, Evening Grosbeak, Pine Grosbeak, Redpoll, Red Crossbill,
and Two-barred Crossbill (eBird White-winged Crossbill). The final model has
one Redpoll label, `Acanthis flammea`; preview aliases remain in the policy
for older results. All 20 scientific names in the owl policy occur in the
final model, including both Western and American Barn Owl. This checks label
coverage only; the 0.25 confidence setting has not been calibrated on reviewed
night recordings for the released model.

## Reproduction and validation

The [machine-readable audit](audit.json) contains one row per scientific name,
source hashes, final-model counts, and retained-preview counts. The existing
`build_birdnet_ebird_crosswalk.py` script rebuilds the r2 CSV and manifest from
this audit; the taxonomy tests verify byte-for-byte reproducibility and reject
accepted mappings without scientific-name identity. Regression cases cover
released names, conservative review candidates, non-birds, and old exports.
