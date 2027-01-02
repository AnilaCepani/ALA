# ALA – Albanian Linguistic Annotator

**Albanian lemmatizer, part-of-speech tagger and dependency parser**  
**Lematizues për shqipen dhe anotues morfosintaksor**

[Anila Çepani](https://orcid.org/0000-0002-8400-8987) · University of Tirana · v0.4 source · [DOI 10.5281/zenodo.25868519](https://doi.org/10.5281/zenodo.25868519)

**[Shkarkoni ALA Base për Windows 64-bit · Download ALA Base for Windows x64](https://github.com/AnilaCepani/ALA/archive/54c3c55086f12656305a59665e266e03bcc26d60.zip)**

## Shqip

ALA i kthen trajtat e fjalëve në lemat përkatëse. Mund të ruani vetëm tekstin e lematizuar ose të analizoni edhe klasën e fjalës, tiparet morfologjike dhe lidhjet sintaksore.

1. Shpaketoni ZIP-in me «Extract All». Hapni dosjen ALA dhe klikoni dy herë mbi `HAP_ALA.bat`.
2. Ngjitni tekstin ose zgjidhni skedarët TXT. Teksti përpunohet në kompjuterin tuaj.
3. Për të marrë vetëm lemat, klikoni «Vetëm lematizim · TXT» dhe pastaj «Shkarko TXT».

**ALA Base** përdor modelin v0.3 pa leksikonin shtesë dhe pa rregullat e v0.4. Nisja drejtpërdrejt në Windows mbetet për t’u provuar. Paketa përmban edhe udhëzuesin `UDHEZUESI.html`. Kodi dhe rezultatet e v0.4 gjenden veçmas. Rezultatet e v0.4 nuk vlejnë për ALA Base.

## English

ALA is an Albanian lemmatizer that also assigns part-of-speech tags, morphological features and syntactic dependencies. It uses Universal Dependencies labels with specific conventions for Albanian.

Extract the zip, open the ALA folder and double-click `HAP_ALA.bat`. Paste text or select TXT files. For lemmas only, choose “Vetëm lematizim · TXT” and then “Shkarko TXT”. Processing is local.

**ALA Base** includes the unchanged [v0.3 model](https://github.com/AnilaCepani/ALA/blob/54c3c55086f12656305a59665e266e03bcc26d60/ALA/Programi/MODEL_LICENSE.md) (CC BY 4.0). The processing code was tested on Linux. Native Windows launch awaits verification. The separate v0.4 source release requires an additional lexicon. Its hybrid rules and lexicon are absent from Base. Do not report v0.4 scores for Base.

## Shembull · Example

*Studentët lexojnë librin.* → *student lexoj libër.*

| Forma · Form | Lema · Lemma | UPOS | Lidhja · Relation |
|---|---|---|---|
| *Studentët* | *student* | NOUN | nsubj |
| *lexojnë* | *lexoj* | VERB | root |
| *librin* | *libër* | NOUN | obj |

The local interface supports lemma-only UTF-8 TXT export and includes a copyable citation.

## Korpuset personale · Personal corpora

- **LancsBox X** — Import the XML with existing annotations. Try `[hw="libër"]` or `[class="NOUN"]` in KWIC on the example above.
- **Sketch Engine** — Register the contents of `ALA_config.txt` under My Sketch Engine → My templates as `ALA_UD_26` once per account. Select Albanian and that template for each new corpus, then upload only `ALA.vert`. In Concordance → Advanced → CQL, try `[tag="NOUN" & case="Acc" & deprel="obj"]`.

The queries illustrate how to search exported annotations. Word Sketch grammar compilation remains unverified.

## Reproducing the frozen v0.4 configuration with authorized local files
Place the original weights in MODELI_UDPIPE/ALA_v0_3.udpipe and the original lexicon in RREGULLAT/lema_train.json. Check the digests against MANIFESTI_BURIMEVE.json and PROFILI_DEV.json. Keep line endings unchanged. The release does not grant rights to these external resources.

If you have authorized access to the original 1,252-sentence training partition, you can reconstruct the lexicon locally with `python rebuild_lexicon.py /path/to/ALA-train-baze.conllu`. The script checks the source and output hashes before writing, never replaces an existing resource, and accepts --check for verification only. No development or test file is needed.

With Python 3.12 in an isolated environment, install dependencies using `python -m pip install -r gui_requirements.txt` and run `python nderfaqja.py`. Select the text input or a directory of UTF-8 TXT files. Outputs include CoNLL-U, Excel, XML, TSV and VERT. KORPUSET.txt contains instructions in Albanian.

## Scope
Original software is licensed under MIT. See LICENSE, CITATION.cff and THIRD_PARTY_NOTICES.md. Private evaluation materials are excluded. ALA uses Albanian annotation conventions that differ from the default UD validator profile. Independent human evaluation is pending.

## Evaluation

See [Evaluation and limitations](EVALUATION.md) for results by genre. The 1,021-sentence reference was revised with access to automatic analyses. Scores on that reference are diagnostic and do not establish independent human validation.

## Si të citoni ALA-n · How to cite ALA

**ALA Base** · Çepani, A. *ALA – Albanian Linguistic Annotator, base model v0.3*. [Windows distribution](https://github.com/AnilaCepani/ALA/tree/54c3c55086f12656305a59665e266e03bcc26d60). Identify this model in your methods. The DOI below refers to the separate source release.

Çepani, A. (2027). *ALA – Albanian Linguistic Annotator* (Version 0.4) [Computer software, source distribution]. Zenodo. https://doi.org/10.5281/zenodo.25868519
