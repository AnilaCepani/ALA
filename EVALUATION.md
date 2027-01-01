# ALA v0.4 • Evaluation and limitations

Anila Çepani · University of Tirana · 1 January 2027

## What was compared

The base system uses the v0.3 UDPipe weights. The v0.4 system applies the frozen development-selected lexical and morphological rules to the same predictions. No training was performed during evaluation. The comparison measures the combined effect of postprocessing. The segmenter and dependency trees are identical across the two conditions.

The earlier internal test contains 157 sentences and 2,705 reference words. It was examined during development. On fixed tokens the two systems produced 2,425 and 2,438 correct lemmas respectively. This test and the larger diagnostic corpus below have different sampling and annotation histories. Their percentages cannot be read as a learning curve.

## Document screening and reference provenance

One confirmed shared source document accounted for seven of 1,028 reference sentences. After excluding them, 775 input files yielded 1,021 reference sentences and 24,004 syntactic words. The system produced 23,940 words and 23,851 aligned pairs. Incomplete source identifiers prevent a guarantee of complete separation. The reference was revised with access to automatic analyses. Agreement with that reference can overestimate performance on unseen text. The planned blind human reannotation covers 40 sentences per genre. No independent scores are reported here.

## Agreement by genre (%)

Lemma accuracy uses correct lemmas divided by aligned words. The other six figures use CoNLL 2018 F1, calculated as twice the correct count divided by the sum of reference and predicted counts for the metric. MLAS and BLEX use restricted denominators. Pooled rows use sums of counts.

| Genre | System | Lemma accuracy | UPOS | UFeats | UAS | LAS | MLAS | BLEX |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Overall | v0.3 | 97.07 | 96.75 | 91.57 | 92.18 | 89.40 | 76.89 | 83.19 |
| Overall | v0.4 | 97.45 | 96.75 | 91.75 | 92.18 | 89.40 | 77.17 | 83.80 |
| Journalistic | v0.3 | 96.52 | 96.74 | 90.86 | 92.31 | 89.89 | 78.07 | 84.09 |
| Journalistic | v0.4 | 97.01 | 96.74 | 91.02 | 92.31 | 89.89 | 78.37 | 84.89 |
| Legal | v0.3 | 98.06 | 97.97 | 94.06 | 94.29 | 92.13 | 81.89 | 87.25 |
| Legal | v0.4 | 98.16 | 97.97 | 94.15 | 94.29 | 92.13 | 82.05 | 87.37 |
| Literary | v0.3 | 96.21 | 94.65 | 89.85 | 89.94 | 86.49 | 71.75 | 78.46 |
| Literary | v0.4 | 96.92 | 94.65 | 90.15 | 89.94 | 86.49 | 72.15 | 79.58 |
| Political | v0.3 | 97.61 | 97.11 | 91.71 | 92.45 | 88.97 | 75.41 | 82.64 |
| Political | v0.4 | 97.86 | 97.11 | 92.00 | 92.45 | 88.97 | 75.89 | 83.09 |
| Scientific | v0.3 | 96.82 | 97.00 | 91.15 | 91.62 | 89.19 | 76.72 | 82.94 |
| Scientific | v0.4 | 97.18 | 97.00 | 91.20 | 91.62 | 89.19 | 76.80 | 83.54 |
| Sensitivity | v0.3 | 97.05 | 96.71 | 91.52 | 92.14 | 89.32 | 76.76 | 83.07 |
| Sensitivity | v0.4 | 97.43 | 96.71 | 91.69 | 92.14 | 89.32 | 77.04 | 83.69 |

The sensitivity rows omit 16 unresolved sentences, leaving 1,005 sentences and 23,570 reference words. Both systems use the same exclusions. The effect on v0.4 lemma accuracy is about −0.013 percentage points. This calculation measures sensitivity to exclusion. It cannot resolve individual annotations.

## Error analysis

Among aligned words, lemma disagreements fell from 698 to 609 and universal feature disagreements from 1,899 to 1,857. Case accounted for 1,165 feature discrepancies, including 816 conflicting values and 349 cases with a missing value on one side. A word can differ in several features. Both systems had 1,753 head disagreements and 666 additional relation disagreements with the correct head. Another 153 reference words lacked an aligned prediction. These figures describe discrepancies with the working reference.

## Technical validation

The complete 1,028-sentence reference passed levels 1 and 2 of udtools 0.2.9 with language sq. Levels 3, 4 and 5 returned 328, 3,681 and 3,804 errors respectively, with 384 warnings at level 5. Counts are cumulative. Among the level 5 findings, 1,976 concern Case on ADP, retained to express the governed case. A repeated object relation can reflect Albanian clitic doubling. Each such analysis depends on the construction. The project also treats modal uses of *mund* as AUX. The corpus has no claim to full UD conformity.

All 443 registered checks across 155 numbered decisions passed at their designated sites. These checks do not establish exhaustive coverage. The local backend reproduced both archived analyses for each of 776 inputs. The XML export had 24,030 graphic units and TSV and VERT agreed on 24,160 syntactic rows. These export counts precede document exclusion. Native Windows launch and imports into LancsBox and Sketch Engine remain unverified.

## Reuse

The accompanying aggregate tables contain no sentences. The main score column is score_pct. full_pct refers to all 1,028 sentences and delta_pp measures the effect of exclusion against that reference for the same system. To compare systems subtract base from hybrid within the same scope and genre. Run `python check_scores.py` from the repository root to recompute percentages from counts. Recomputing predictions requires separately authorized resources.

Scoring method · [CoNLL 2018 shared task evaluation](https://universaldependencies.org/conll18/evaluation.html)
