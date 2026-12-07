# -*- coding: utf-8 -*-
"""Szintetikus, anonimizált EMC riport .docx generátor.

Csak standard könyvtár: zipfile + kézzel írt WordprocessingML. A képek a
saját raster.py PNG-írójával készülnek. A generált fájlok tartalma
szándékosan anonim (PROJECTNAME, R13D21L, SbW).
"""
from __future__ import annotations

import os
import sys
import zipfile
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from emc_analyzer import raster

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
V_NS = "urn:schemas-microsoft-com:vml"
O_NS = "urn:schemas-microsoft-com:office:office"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"

DOC_HEADER = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<w:document xmlns:w="%s" xmlns:r="%s" xmlns:v="%s" xmlns:o="%s" '
    'xmlns:a="%s"><w:body>' % (W_NS, R_NS, V_NS, O_NS, A_NS))
DOC_FOOTER = (
    '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
    '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134"/></w:sectPr>'
    '</w:body></w:document>')

STYLES_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<w:styles xmlns:w="%s">'
    '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri"/>'
    '<w:sz w:val="20"/></w:rPr></w:rPrDefault></w:docDefaults>'
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
    '<w:name w:val="Normal"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/>'
    '<w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:numPr><w:ilvl w:val="0"/>'
    '<w:numId w:val="1"/></w:numPr><w:outlineLvl w:val="0"/></w:pPr>'
    '<w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/>'
    '<w:basedOn w:val="Normal"/><w:pPr><w:numPr><w:ilvl w:val="1"/>'
    '<w:numId w:val="1"/></w:numPr><w:outlineLvl w:val="1"/></w:pPr>'
    '<w:rPr><w:b/><w:sz w:val="24"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/>'
    '<w:basedOn w:val="Normal"/><w:pPr><w:numPr><w:ilvl w:val="2"/>'
    '<w:numId w:val="1"/></w:numPr><w:outlineLvl w:val="2"/></w:pPr>'
    '<w:rPr><w:b/><w:sz w:val="22"/></w:rPr></w:style>'
    '</w:styles>' % W_NS)

NUMBERING_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<w:numbering xmlns:w="%s">'
    '<w:abstractNum w:abstractNumId="0">'
    '<w:lvl w:ilvl="0"><w:start w:val="3"/><w:numFmt w:val="decimal"/>'
    '<w:lvlText w:val="%%1"/><w:pStyle w:val="Heading1"/></w:lvl>'
    '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
    '<w:lvlText w:val="%%1.%%2"/><w:pStyle w:val="Heading2"/></w:lvl>'
    '<w:lvl w:ilvl="2"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
    '<w:lvlText w:val="%%1.%%2.%%3"/><w:pStyle w:val="Heading3"/></w:lvl>'
    '</w:abstractNum>'
    '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
    '</w:numbering>' % W_NS)


def _run(text, color=None, bold=False):
    # type: (str, str, bool) -> str
    rpr = []
    if bold:
        rpr.append("<w:b/>")
    if color:
        rpr.append('<w:color w:val="%s"/>' % color.lstrip("#"))
    rpr_xml = "<w:rPr>%s</w:rPr>" % "".join(rpr) if rpr else ""
    return ('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' %
            (rpr_xml, escape(text)))


class DocBuilder(object):
    """WordprocessingML dokumentum építése."""

    def __init__(self):
        self.body = []
        self.media = {}
        self.rels = []
        self.rel_seq = 10
        self.bm_id = 0

    def _bookmark(self, name):
        self.bm_id += 1
        return ('<w:bookmarkStart w:id="%d" w:name="%s"/>'
                '<w:bookmarkEnd w:id="%d"/>' % (self.bm_id, name, self.bm_id))

    def heading(self, text, level, bookmarks=()):
        parts = ['<w:p><w:pPr><w:pStyle w:val="Heading%d"/></w:pPr>' % level]
        for name in bookmarks:
            parts.append(self._bookmark(name))
        parts.append(_run(text))
        parts.append("</w:p>")
        self.body.append("".join(parts))

    def para(self, text, color=None, bold=False):
        self.body.append("<w:p>%s</w:p>" % _run(text, color, bold))

    def image(self, data, ext="png", width_pt=400, height_pt=200):
        rid = "rId%d" % self.rel_seq
        name = "media/image%d.%s" % (self.rel_seq, ext)
        self.rel_seq += 1
        self.media["word/" + name] = data
        self.rels.append(
            '<Relationship Id="%s" Type="%s/image" Target="%s"/>' % (rid, R_NS, name))
        self.body.append(
            '<w:p><w:r><w:pict><v:shape style="width:%dpt;height:%dpt">'
            '<v:imagedata r:id="%s" o:title=""/></v:shape></w:pict></w:r></w:p>'
            % (width_pt, height_pt, rid))

    def table(self, rows, header=False):
        ncols = max(len(r) for r in rows) if rows else 1
        out = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr>'
               '<w:tblGrid>%s</w:tblGrid>' % ("".join(
                   '<w:gridCol w:w="2200"/>' for _ in range(ncols)))]
        for row_index, row in enumerate(rows):
            out.append("<w:tr>")
            for cell in row:
                if isinstance(cell, dict):
                    text = cell.get("text", "")
                    color = cell.get("color")
                    bold = cell.get("bold", header and row_index == 0)
                    span = int(cell.get("span", 1))
                else:
                    text = cell
                    color = None
                    bold = header and row_index == 0
                    span = 1
                tcpr = "<w:tcPr><w:tcW w:w=\"2200\" w:type=\"dxa\"/>"
                if span > 1:
                    tcpr += '<w:gridSpan w:val="%d"/>' % span
                tcpr += "</w:tcPr>"
                paragraphs = "".join(
                    "<w:p>%s</w:p>" % _run(line, color, bold)
                    for line in str(text).split("\n"))
                out.append("<w:tc>%s%s</w:tc>" % (tcpr, paragraphs))
            out.append("</w:tr>")
        out.append("</w:tbl>")
        self.body.append("".join(out))
        # Word-ben a táblázat után bekezdés kell
        self.body.append("<w:p/>")

    def kv_table(self, headers, values):
        self.table([headers, values])

    def save(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        document = DOC_HEADER + "".join(self.body) + DOC_FOOTER
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Default Extension="emf" ContentType="image/x-emf"/>'
            '<Default Extension="jpg" ContentType="image/jpeg"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
            '</Types>')
        root_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="%s/officeDocument" Target="word/document.xml"/>'
            '</Relationships>' % R_NS)
        doc_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="%s/styles" Target="styles.xml"/>'
            '<Relationship Id="rId2" Type="%s/numbering" Target="numbering.xml"/>'
            '%s</Relationships>' % (R_NS, R_NS, "".join(self.rels)))
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("word/document.xml", document)
            zf.writestr("word/styles.xml", STYLES_XML)
            zf.writestr("word/numbering.xml", NUMBERING_XML)
            zf.writestr("word/_rels/document.xml.rels", doc_rels)
            for name, data in self.media.items():
                zf.writestr(name, data)


def rc(text, color=None, bold=False):
    return {"text": text, "color": color, "bold": bold}


def _chart():
    return raster.render_chart_png()


def _fake_emf():
    return b"\x01\x00\x00\x00 EMF" + b"\x00" * 120


def _example1(b):
    b.heading("AN, 30 \u2013 120 MHz, IGN, [QP]", 2, ["_Toc9002", "_Ref9002"])
    b.para("Folder name: 260728_0835_SBBP_AN_FFT_R13D21L_PROJECTNAME_B0_"
           "30-120MHz_120kHz_QPAV_IGN_Mode4_MOD_8")
    b.kv_table(["Artificial Network", "Connector", "Preamplifier", "Receiver",
                "Attenuation"], ["NNMB-8124", "IGN", "-", "ESRP", "10 dB external"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["30 \u2013 120 MHz", "120kHz", "30 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Quasi-Peak (QP)")
    b.image(_chart(), "png")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "120 kHz AV margin/deviation", "120 kHz QP margin/deviation", "Result"],
        ["SA1/ FM 1", "75 - 90", "",
         rc("-4.67 dB", "#FF0000"), rc("FAIL", "#E00000")],
        ["G3/ FM 2", "87.5 - 108", "",
         rc("1,12 dB", "#00B050"), rc("PASS", "#00B046")],
    ], header=True)


def _example2(b):
    b.heading("RE_BIC, 30 \u2013 245 MHz, Horizontal", 2)
    b.para("Folder name: 260713_1553_SBBP_RE_BIC_FFT_R13D21L_ PROJECTNAME _B0_"
           "30-245MHz_120kHz_PKAV_Horizontal_Mode_2")
    b.kv_table(["Antenna", "Polarization", "Preamplifier", "Receiver",
                "Attenuation"], ["BBA 9106 + VHBA 9123", "Horizontal",
                                 "BBV 9743 B", "ESRP", "0 dB"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["30 \u2013 245 MHz", "120kHz", "30 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Peak (PK)")
    b.image(_chart(), "png")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "120 kHz AV margin/deviation", "120 kHz PK margin/deviation", "Result"],
        ["M1", "30 - 75", "45.46 dB", "", "PASS"],
        ["M2", "75 - 400", "26.65 dB", "", "PASS"],
        ["G5/ DAB", "172 - 242", "8.3 dB", "4.75 dB", "PASS"],
    ], header=True)


def _example3(b):
    b.heading("CP, 0.15 \u2013 30 MHz, Common, side_B, 50mm, [QP]", 2, ["_Ref9003"])
    b.para("Folder name: 260826_1544_SBBP_CP_FFT_R12_PROEJCT_D2_0.15-30MHz_9kHz_"
           "QPAV_Common_50mm_side_B_Mode1_OriChk")
    b.kv_table(["Probe", "Probe position", "Harness", "Receiver"],
               ["EZ17", "50mm", "side_B", "ESRP"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["0.15 \u2013 30 MHz", "9kHz", "2.25 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Quasi-Peak (QP)")
    b.image(_chart(), "png")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "9 kHz AV margin/deviation", "9 kHz QP margin/deviation", "Result"],
        ["LW", "0.15 - 0.28", "21.2 dB", "21.97 dB", "PASS"],
        ["AM", "0.53 - 1.7", rc("-4.87 dB", "#FF0000"),
         rc("-3.15 dB", "#FF0000"), rc("FAIL", "#E00000")],
        ["SW", "1.7 - 30", rc("-5.84 dB", "#FF0000"),
         rc("-5.04 dB", "#FF0000"), rc("FAIL", "#E00000")],
    ], header=True)


def _ambient(b):
    b.heading("AN, 0.1 \u2013 30 MHz, Ambient noise \u2013 PROJECT X, Mode4, Original", 2)
    b.para("Folder name: 260801_0900_SBBP_AN_FFT_PROJECT_X_0.1-30MHz_9kHz_QPAV_"
           "Ambient_noise_Mode4_Original")
    b.kv_table(["Artificial Network", "Connector", "Preamplifier", "Receiver",
                "Attenuation"], ["NNMB-8124", "IGN", "-", "ESRP", "10 dB external"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["0.1 \u2013 30 MHz", "9kHz", "2.25 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Quasi-Peak (QP)")
    b.image(_chart(), "png")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "9 kHz AV margin/deviation", "9 kHz QP margin/deviation", "Result"],
        ["AMB", "0.15 - 30", "30 dB", "30 dB", "PASS"],
    ], header=True)


def _example4(b):
    b.heading("AN, 0.1 \u2013 30 MHz, IGN, [QP] \u2013 R13D21L PROJECT B0, "
              "Mode4, Original", 2, ["_Toc9101"])
    b.para("Folder name: 260728_0835_SBBP_AN_FFT_R13D21L_PROJECT_B0_0.1-120MHz_"
           "120kHz_QPAV_IGN_Mode2_Tuned")
    b.kv_table(["Artificial Network", "Connector", "Preamplifier", "Receiver",
                "Attenuation"], ["NNMB-8124", "IGN", "-", "ESRP", "10 dB external"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["0.1 \u2013 30 MHz", "120kHz", "30 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Quasi-Peak (QP)")
    b.image(_chart(), "png")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "120 kHz AV margin/deviation", "120 kHz QP margin/deviation", "Result"],
        ["G1/ MW", "0.53 - 1.7", "42.14 dB", "44.92 dB", "PASS"],
        ["MW2", "1.7 - 30", rc("-2.0 dB", "#00B050"), "1.0 dB",
         rc("PASS", "#00B046")],
    ], header=True)


def _example5(b):
    b.heading("AN, 30 \u2013 120 MHz, BAT-_A \u2013 SbW PROEJCT B0, M3, HWA", 2)
    b.para("Folder name: 261014_1150_SBBP_AN_FFT_SbW_PROJECT_B0_30-120MHz_PKAV_"
           "BAT_A_VehiConn_M3_5A_HWA")
    b.kv_table(["Artificial Network", "Connector", "Preamplifier", "Receiver",
                "Attenuation"], ["NNMB-8124", "BAT-_A", "-", "ESRP", "0 dB"])
    b.table([[{"text": "Setup details", "span": 2}], ["Cable", "5 m"]], header=True)
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["30 \u2013 120 MHz", "120kHz", "30 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Peak (PK)")
    b.image(_chart(), "png")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "120 kHz AV margin/deviation", "120 kHz PK margin/deviation", "Result"],
        ["FM", "70 - 120", rc("-7.36 dB", "#FF0000"), "",
         rc("FAIL", "#E00000")],
    ], header=True)


def _example6(b):
    b.heading("RE_BIC, 30 \u2013 241 MHz, Horizontal \u2013 SbW PROJECT B0, "
              "GDU_STBY, HWA+RWA", 2, ["_Toc9102"])
    b.para("Folder name: 261015_1823_SBBP_RE_BIC_FFT_SbW_ PROJECT _B0_"
           "30-241MHz_9kHz_QP_Horizontal_M1p2_STBY_HWA_and_RWA")
    b.kv_table(["Antenna", "Polarization", "Preamplifier", "Receiver",
                "Attenuation"], ["BBA 9106 + VHBA 9123", "Horizontal",
                                 "BBV 9743 B", "ESRP", "0 dB"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["30 \u2013 241 MHz", "120kHz", "30 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Peak (PK)")
    b.image(_fake_emf(), "emf")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "120 kHz AV margin/deviation", "120 kHz PK margin/deviation", "Result"],
        ["B_", "30 - 70", "35.24 dB", "38.69 dB", "PASS"],
        ["FM", "70 - 120", "4.31 dB", "1.32 dB", "PASS"],
        ["DAB", "141 - 174", rc("-6.72 dB", "#FF0000"),
         rc("-9.2 dB", "#FF0000"), rc("FAIL", "#E00000")],
        ["TV", "174 - 241", "3.63 dB", "0.44 dB", "PASS"],
    ], header=True)


def _broken_block(b):
    b.heading("RE_BIC, 30 \u2013 100 MHz, Vertical", 3)
    b.para("Folder name: 261016_1010_SBBP_RE_BIC_FFT_PROJECT_B0_30-100MHz_"
           "120kHz_PKAV_Vertical_Mode2_Original")
    b.kv_table(["Antenna", "Polarization", "Receiver"],
               ["BBA 9106", "Vertical", "ESRP"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["30 \u2013 100 MHz", "120kHz", "30 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Peak (PK)")
    # szándékosan nincs eredménytábla -> hibatűrési teszt


def _immunity(b):
    b.heading("Immunity", 1, ["_Toc9200"])
    b.heading("RI112 BCI, CW, AM", 2, ["_Toc9201"])
    b.para("Result: FAILED")
    b.table([["Operating mode", "Result"], ["Mode1", "FAILED"]], header=True)
    b.heading("RI112 BCI, CW, PM", 2, ["_Toc9202"])
    b.para("PASSED")
    b.heading("RI114 Antenna immunity, AM 80%", 2)
    b.para("PASSED")


def _summary(b):
    b.heading("Summary", 1)
    b.para("PASS")


def build_main(path):
    b = DocBuilder()
    b.heading("Conducted Emissions", 1, ["_Toc9001"])
    _example1(b)
    _example2(b)
    _example3(b)
    _ambient(b)
    b.heading("Radiated Emissions", 1, ["_Toc9100"])
    _example4(b)
    _example5(b)
    _example6(b)
    _broken_block(b)
    _immunity(b)
    _summary(b)
    b.save(path)
    return path


def build_second(path):
    b = DocBuilder()
    b.heading("Conducted Emissions", 1)
    b.heading("AN, 150 kHz \u2013 30 MHz, IGN, [QP]", 2, ["_Toc9301"])
    b.para("Folder name: 260905_1010_SBBP_AN_FFT_R99_PROJECT_B0_150kHz-30MHz_"
           "9kHz_QPAV_IGN_Mode1_Original")
    b.kv_table(["Artificial Network", "Connector", "Receiver"],
               ["NNMB-8124", "IGN", "ESRP"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["150 kHz \u2013 30 MHz", "9kHz", "2.25 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Quasi-Peak (QP)")
    b.image(_chart(), "png")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "9 kHz AV margin/deviation", "9 kHz QP margin/deviation", "Result"],
        ["LW", "0.15 - 0.5", "12.0 dB", "9.5 dB", "PASS"],
        ["MW", "0.5 - 30", rc("-3.1 dB", "#FF0000"),
         rc("-1.2 dB", "#FF0000"), rc("FAIL", "#E00000")],
    ], header=True)
    b.save(path)
    return path


def build_third(path):
    b = DocBuilder()
    b.heading("Radiated Emissions", 1)
    b.heading("RE_BIC, 30 \u2013 1000 MHz, Vertical", 2)
    b.para("Folder name: 260906_1110_SBBP_RE_BIC_FFT_R99_PROJECT_B0_30-1000MHz_"
           "120kHz_PKAV_Vertical_Mode2_Original")
    b.kv_table(["Antenna", "Polarization", "Receiver"],
               ["BBA 9106", "Vertical", "ESRP"])
    b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
               ["30 \u2013 1000 MHz", "120kHz", "30 kHz", "1000 ms / FFT"])
    b.para("Green: Average (AV), Black: Peak (PK)")
    b.image(_chart(), "png")
    b.table([
        ["Band/ Test No.", "Frequency range [MHz]",
         "120 kHz AV margin/deviation", "120 kHz PK margin/deviation", "Result"],
        ["B_", "30 - 1000", "10.2 dB", "6.4 dB", "PASS"],
    ], header=True)
    b.save(path)
    return path


def make_sample_batch(dest_dir):
    """Három szintetikus fájl (fő + második + almappa)."""
    os.makedirs(dest_dir, exist_ok=True)
    files = [
        build_main(os.path.join(dest_dir, "report_main.docx")),
        build_second(os.path.join(dest_dir, "report_second.docx")),
        build_third(os.path.join(dest_dir, "sub", "report_third.docx")),
    ]
    return files


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    dest = os.path.join(os.path.dirname(here), "samples", "synthetic")
    files = make_sample_batch(dest)
    for path in files:
        print(path)


if __name__ == "__main__":
    main()
