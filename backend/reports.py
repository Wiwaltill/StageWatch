from datetime import datetime
from .phases import LABELS

TERMS = {
    "info": "Information",
    "warning": "Warnung",
    "error": "Fehler",
    "critical": "Kritisch",
    "ok": "OK",
    "unknown": "Unbekannt",
    "unconfigured": "Nicht konfiguriert",
    "maintenance": "Wartung",
    "stale": "Veraltet",
}

from io import BytesIO
from html import escape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor


def pdf(run):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=48,
        bottomMargin=48,
        title="StageWatch Systemcheck",
    )
    styles = getSampleStyleSheet()
    styles["Heading2"].textColor = HexColor("#11695e")

    def line(s, style="Normal"):
        return Paragraph(escape(str(s)), styles[style])

    data = run["data"]

    def page(canvas, doc):
        canvas.setFont("Helvetica", 9)
        canvas.drawString(40, 24, "STAGEWATCH   /   SYSTEMCHECK   " + str(run["id"]))
        canvas.drawRightString(552, 24, "Seite " + str(doc.page))

    story = [
        line(data["production"], "Title"),
        line(
            ("DEMO - " if data.get("demo") else "")
            + data["target"]["name"]
            + " / Vorabprüfung",
            "Heading2",
        ),
        line(
            f'{datetime.fromtimestamp(run["started"]):%d.%m.%Y %H:%M:%S}   |   Dauer {run["finished"]-run["started"]} s   |   {data["summary"]}'
        ),
        line("Automatische Prüfung", "Heading2"),
    ]

    def readings(results):
        for name, r in results.items():
            stamp = (
                datetime.fromtimestamp(r["stamp"]).strftime("%H:%M:%S")
                if r["stamp"]
                else "Zeit unbekannt"
            )
            yield line(
                name
                + " / "
                + stamp
                + " - "
                + " | ".join(
                    title + " " + TERMS.get(r[k], r[k])
                    for k, title in zip(
                        ["network", "communication", "operation", "signal"],
                        ["Netz", "Komm.", "Betrieb", "Signal"],
                    )
                )
            )
            for key, v in r["metrics"].items():
                yield line(
                    key
                    + (" (Schätzung)" if key.startswith("recording_time") else "")
                    + "   "
                    + str(v),
                    "BodyText",
                )

    for x in data["auto"]:
        a = x["assessment"]
        story.append(
            KeepTogether(
                [
                    line(
                        f'{x["name"]} - {a["state"]} ({TERMS[a["level"]]})', "Heading4"
                    ),
                    line(
                        f'{x["trade"]} / Technik: {TERMS[x["status"]]} / {a["origin"]} / {a["detail"]}'
                    ),
                    line(
                        "Soll: "
                        + ", ".join(
                            " ".join(
                                [
                                    LABELS[r["key"]],
                                    r.get("metric", ""),
                                    r.get("value", ""),
                                ]
                            )
                            for r in a["rules"]
                        )
                    ),
                    *readings(x["results"]),
                    Spacer(1, 5),
                ]
            )
        )
    if data.get("issues"):
        story.append(line("Bestehende Meldungen beim Start", "Heading2"))
        for issue in data["issues"]:
            story.append(
                line(
                    issue["name"]
                    + " - "
                    + TERMS[issue["level"]]
                    + " - "
                    + issue["reason"]
                )
            )
    if data["manual"]:
        story.append(line("Manuelle Prüfungen", "Heading2"))
    for t in data["manual"]:
        story.extend(
            [
                line(t["trade"] + " / " + t["title"] + " - " + t["status"], "Heading4"),
                line(
                    f'{t["owner"]}   {t["comment"]}   {datetime.fromtimestamp(t["stamp"]) if t["stamp"] else ""}'
                ),
            ]
        )
    doc.build(story, onFirstPage=page, onLaterPages=page)
    return buffer.getvalue()
