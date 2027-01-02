"""Citation for the public ALA source distribution."""
from pathlib import Path
import shutil

ORCID = "https://orcid.org/0000-0002-8400-8987"
APA = ("Çepani, A. (2027). ALA – Albanian Linguistic Annotator "
       "(Version 0.4) [Source code]. Zenodo. https://doi.org/10.5281/zenodo.25868519")
BIB = """@software{CepaniALA04,
  author = {Çepani, Anila},
  title = {{ALA} – {Albanian Linguistic Annotator}},
  version = {0.4},
  year = {2027},
  publisher = {Zenodo},
  doi = {10.5281/zenodo.25868519},
  note = {Source distribution. Analysis used the v0.3 base model only}
}
"""
INFO = "Anila Çepani · University of Tirana · " + ORCID
STATUS = "Analiza përdori modelin bazë v0.3 pa përpunim hibrid. DOI-ja identifikon vetëm kodin dhe rezultatet e v0.4."

def write(folder):
    (folder/'CITATION.txt').write_text(f"Çepani, A. ALA Base v0.3, https://github.com/AnilaCepani/ALA.\nKodi burimor / Source code\n{APA}\n\n{INFO}\n{STATUS}\n", encoding="utf-8")
    (folder/'CITATION.bib').write_text(BIB, encoding="utf-8")
    shutil.copyfile(Path(__file__).with_name("CITATION.cff"), folder/'CITATION.cff')

def sheet(wb):
    ws = wb.add_worksheet("Citimi")
    ws.set_column(0, 0, 83)
    ws.hide_gridlines(2)
    title = wb.add_format(dict(bold=True, bg_color="#00655E", font_color="white", indent=1))
    body = wb.add_format(dict(text_wrap=True, valign="vcenter", indent=1))
    for i, (text, height) in enumerate([("Si të citoni ALA-n",28),(APA,76),
                                         ("Autorësia",26),(INFO+"\n"+STATUS,58),
                                         ("BibTeX",26),(BIB,180)]):
        ws.set_row(i, height)
        ws.write_string(i, 0, text, title if i%2==0 else body)
