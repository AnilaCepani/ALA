# ALA – Albanian Linguistic Annotator
Anila Çepani · University of Tirana · v0.4 · source distribution

This archive contains the local annotation software and export templates for code review. The statistical weights, training-derived lexicon, corpora and evaluation texts are excluded. The software cannot annotate text without both external resources.

## Reproducing the frozen configuration with authorized local files
Place the original weights in MODELI_UDPIPE/ALA_v0_3.udpipe and the original lexicon in RREGULLAT/lema_train.json. Check the digests against MANIFESTI_BURIMEVE.json and PROFILI_DEV.json. Keep line endings unchanged. The release does not grant rights to these external resources.

If you have authorized access to the original 1,252-sentence training partition, you can reconstruct the lexicon locally with `python rebuild_lexicon.py /path/to/ALA-train-baze.conllu`. The script checks the source and output hashes before writing, never replaces an existing resource, and accepts --check for verification only. No development or test file is needed.

With Python 3.12 in an isolated environment, install dependencies using `python -m pip install -r gui_requirements.txt` and run `python nderfaqja.py`. Select the text input or a directory of UTF-8 TXT files. Outputs include CoNLL-U, Excel, XML, TSV and VERT. External imports and Word Sketch compilation require separate verification. KORPUSET.txt contains instructions in Albanian.

## Scope
Original software is licensed under MIT. See LICENSE, CITATION.cff and THIRD_PARTY_NOTICES.md. Private evaluation materials are excluded. ALA uses Albanian annotation conventions that differ from the default UD validator profile. Independent human evaluation is pending.

## Results and citation

Read [Evaluation and limitations](EVALUATION.md) for genre-specific scores. The local interface supports lemma-only UTF-8 TXT export and includes a copyable citation. Cite Anila Çepani, ALA - Albanian Linguistic Annotator, version 0.4, source distribution. No public weights or lexicon are included.
