# Data provenance and annotation policy

## Source attribution

The pilot corpus includes consolidated SALT material. See Kote et al. (2024)
and THIRD_PARTY_NOTICES.md for the source and attribution details.

## Corpus partitions

The initial split comprised 1,252 training sentences (21,823 UD words),
157 development sentences (2,687 words) and 157 test sentences (2,705 words).
The expanded training set adds 267 reviewed sentences (8,808 words) to yield 1,519 sentences / 30,631 words. Dev and
Test remain unchanged. 300 candidates were preannotated and reviewed in
targeted adjudication, not fully human certified. Thirty-two remained on
hold and one tabular fragment was excluded. Retained archive genre labels:
53 news, 56 news/interviews, 53 institutional news, 56 unclassified, 49
official/administrative/legal. Source URLs are in the internal ledger;
no underlying training or evaluation text is included.
Overlap checks found no reported exact or near matches in the screened
material against base, Dev, Test or candidate benchmarks. This does not
prove document-level separation. Neither candidate benchmark was certified
as gold nor added to training. The fixed test was previously examined.

ALA distinguishes finite subordinate clauses from most non-predicative
Albanian non-finite forms: VERB/advmod for an adverbial non-finite form;
acl for infinitival nominal modifiers; xcomp for appropriate complements.
Finite të + verb has Mood=Sub where genuinely subjunctive; do të requires
context (including indicative future-in-the-past). These are annotations
in training, not syntactic rewrite rules active in the morph profile.
UD validator Level 2 passed all five input files; Level 3 returned code 1
in all five. Train contains 218 VERB/advmod tokens; validator has 226
rel-upos-advmod messages, not the same count. Other unresolved diagnostics
include PronType, multiple objects, punctuation and fixed relations.
ALA does not assert full UD conformity. The author confirmed model
distribution rights; check the original source permissions, attribution and
train-derived lexicon scope before public release.
