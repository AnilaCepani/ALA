"""Citation material for the private beta. No release date or DOI assigned."""
from pathlib import Path
import shutil

ORCID = "https://orcid.org/0000-0002-8400-8987"
APA = ("Çepani, A. (n.d.). ALA – Albanian Linguistic Annotator "
       "(Version 0.4, beta) [Computer software]. University of Tirana.")
BIB = """@misc{CepaniALA04,
  author = {Çepani, Anila},
  title = {{ALA} – {Albanian Linguistic Annotator}},
  howpublished = {Computer software, University of Tirana},
  note = {Version 0.4, unpublished beta}
}
"""
INFO = "Anila Çepani · University of Tirana · " + ORCID
STATUS = "Version paraprak për përdorim privat. Ende pa DOI."

def write(folder):
    (folder/'CITATION.txt').write_text(f"{APA}\n\n{INFO}\n{STATUS}\n", encoding="utf-8")
    (folder/'CITATION.bib').write_text(BIB, encoding="utf-8")
    shutil.copyfile(Path(__file__).with_name("CITATION.cff"), folder/'CITATION.cff')

def sheet(wb):
    ws = wb.add_worksheet("Citimi")
    ws.set_column(0, 0, 83)
    ws.hide_gridlines(2)
    title = wb.add_format(dict(bold=True, bg_color="#00655E", font_color="white", indent=1))
    body = wb.add_format(dict(text_wrap=True, valign="vcenter", indent=1))
    for i, (text, height) in enumerate([("Si të citoni ALA-n",28),(APA,52),
                                         ("Autorësia",26),(INFO+"\n"+STATUS,58),
                                         ("BibTeX",26),(BIB,126)]):
        ws.set_row(i, height)
        ws.write_string(i, 0, text, title if i%2==0 else body)
