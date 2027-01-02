"""End-to-end responsive screenshot checks, isolated loopback demo database."""

import argparse
import os
import secrets
import socket
import tempfile
import threading
from pathlib import Path
import uvicorn
from playwright.sync_api import sync_playwright, expect

SIZES = [
    (1512, 982),
    (1728, 1117),
    (1920, 1080),
    (2560, 1440),
    (3840, 2160),
    (1440, 900),
    (1180, 820),
    (820, 1180),
    (390, 844),
]
PAGES = {
    "Übersicht": ["Systemcheck", "Störungen", "Ereignisprotokoll"],
    "Monitoring": [
        "Systemperformance",
        "Video und NDI",
        "Netzwerk",
        "Recording",
        "Signalwege",
        "Audio und Funk",
        "Licht und Timecode",
    ],
    "Produktion": [
        "Produktionen",
        "Geräte",
        "Betriebsphasen",
        "Erwartungsmatrix",
        "Checklisten",
        "Integrationen",
    ],
    "System": [
        "Einstellungen",
        "Benutzerverwaltung",
        "Sicherungen",
        "Diagnose",
        "Über StageWatch",
    ],
}


def verify(browser, address, output, server):
    errors = []
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(6000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "response",
        lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None,
    )
    button = lambda text: page.get_by_role("button", name=text, exact=True)
    heading = lambda text: page.get_by_role("heading", name=text, exact=True, level=1)

    def check_dialog(selector, label):
        previous = page.viewport_size
        panel = page.locator(selector)
        panel.wait_for()
        for width, height in ((1440, 800), (820, 650), (390, 670), (740, 410)):
            page.set_viewport_size(dict(width=width, height=height))
            page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))")
            assert panel.evaluate("""el => {
                const b = el.getBoundingClientRect()
                const header = el.querySelector(':scope > .row:first-child')
                const bottom = document.elementFromPoint(b.left + b.width / 2, b.bottom - 22)
                return !header?.contains(bottom) && el.contains(bottom) &&
                  b.left >= 8 && b.right <= innerWidth - 8 && b.top >= 8 &&
                  b.bottom <= innerHeight - 8 && el.scrollWidth <= el.clientWidth + 1
            }"""), (label, width)
            if width in (390, 1440):
                page.screenshot(path=output / f"dialog-{label}-{width}.png")
        page.set_viewport_size(previous)

    def capture(name, save=True):
        # Match the first complete frame after a viewport/fullscreen change.
        page.evaluate(
            "() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))"
        )
        failures = page.evaluate(
            """() => {
          let issues=[];
          const phases=document.querySelectorAll(".phaseStats").length;
          if(phases>1 || (phases && document.querySelector(".monbar"))) issues.push("Mehrfache Phasenleiste");
          if(document.querySelectorAll("header.topline,.monbar").length>1)issues.push("Mehrfache Navigation");
          if(document.documentElement.scrollWidth>innerWidth+2)
            issues.push("Überbreite "+document.documentElement.scrollWidth);
          for (const n of document.querySelectorAll('nav button,header button,main .foh-card')) {
            if(n.offsetWidth>0 && n.scrollWidth > n.clientWidth+3) issues.push(n.innerText.slice(0,40));
          }
          const chart=document.querySelector(".foh-performance");
          if(innerWidth>=1024 && chart && document.querySelector(".topline") &&
             !document.querySelector(".phasebar") && !document.querySelector(".sw-controls") && chart.getBoundingClientRect().bottom>innerHeight+1)
             issues.push("Diagramme abgeschnitten bei "+chart.getBoundingClientRect().bottom+" von "+innerHeight);
          if(innerWidth>=1024 && document.querySelector("nav") && document.querySelector(".tools") &&
            document.querySelector("nav").getBoundingClientRect().right>document.querySelector(".tools").getBoundingClientRect().left+2)
             issues.push("Position der Navigation");
          return issues
        }"""
        )
        if failures:
            errors.append([name, failures])
        if save or failures:
            data = page.screenshot(path=output / (name + ".png"), animations="disabled")
            assert (
                int.from_bytes(data[16:20], "big") == page.viewport_size["width"]
                and len(data) > 8000
            )

    page.goto(address)
    heading("Ersteinrichtung").wait_for()
    original_size = page.viewport_size
    for width in (320, 390, 1440):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate("""document.documentElement.scrollWidth <= innerWidth &&
        Array.from(document.querySelectorAll('.gate input:not([type=checkbox]), .gate button.primary')).every(el => {
          const card = el.closest('section').getBoundingClientRect()
          const box = el.getBoundingClientRect()
          const left = box.left - card.left
          const right = card.right - box.right
          return left >= 20 && Math.abs(left - right) < 1
        })""")
    page.set_viewport_size(original_size)
    capture("start")
    page.get_by_label("Benutzername").fill("probe")
    page.get_by_label("Passwort").fill(secrets.token_urlsafe(24))
    button("Administrator anlegen").click()
    heading("Dashboard").wait_for()
    expect(page.get_by_text("Verbunden", exact=True)).to_be_visible()
    expect(page.locator(".foh-card")).to_have_count(4)
    expect(page.locator(".foh-chart svg")).to_have_count(2)
    expect(page.locator(".foh-chart-link")).to_have_attribute("title", "Demo · Simulation · 5 min · Netzwerk RX + TX")
    for label in ("Online", "Warnungen", "Fehler", "Gesamt"):
        button(label).click()
        expect(button(label)).to_have_attribute("aria-pressed", "true")
    def check_alphabetical_order():
        assert page.locator(".foh-row button").evaluate_all("""buttons => {
            const names = buttons.map(button => button.textContent);
            const order = new Intl.Collator("de", {numeric: true, sensitivity: "base"});
            return names.length > 1 && names.every((name, i) =>
                !i || order.compare(names[i-1], name) <= 0);
        }""")

    priority = page.locator(".foh-priority")
    priority.click()
    expect(priority).to_have_attribute("aria-pressed", "false")
    check_alphabetical_order()
    priority.click()
    expect(priority).to_have_attribute("aria-pressed", "true")
    page.locator(".phaseChoice").click()
    expect(page.get_by_label("Aktive Phase")).to_be_visible()
    page.locator(".phaseChoice").click()
    def simulated_light(route):
        response = route.fetch()
        data = response.json()
        data["lights"] = [dict(name="grandMA3 onPC", status="ok", interval=30,
                               stamp=data["sample"]["stamp"], sample=dict(
                                   model="Apple M1 Pro", count=10, total=16*2**30, available=6*2**30,
                                   ram=62.5, pressure=0, swap=0, cpu=25, appCpu=125, appRam=2**30))]
        route.fulfill(response=response, json=data)

    for w, h in SIZES:
        page.set_viewport_size(dict(width=w, height=h))
        expect(page.locator(".foh-chart svg")).to_have_count(2)
        capture(f"dashboard-{w}")
        button("Vollbild").click()
        button("Monitor beenden").wait_for()
        capture(f"monitor-{w}")
        button("Monitor beenden").click()
        heading("Dashboard").wait_for()
        if w in (390, 820, 1440, 2560):
            for group, pages in PAGES.items():
                for title in pages:
                    if title == "Systemperformance":
                        page.route("**/api/system/*?minutes=*", simulated_light)
                    page.locator("nav").get_by_role(
                        "button", name=group, exact=True
                    ).click()
                    page.locator(".menuOptions").get_by_role(
                        "button", name=title, exact=True
                    ).click()
                    heading(title).wait_for()
                    if title == "Systemperformance":
                        panels = page.locator(".mac-comparison .mac-panel")
                        expect(panels).to_have_count(2)
                        expect(panels.last).to_contain_text("125 %")
                        assert panels.evaluate_all("""([a,b], side) =>
                            (a.offsetTop === b.offsetTop) === side &&
                            [a,b].every(p => p.scrollWidth <= p.clientWidth + 1)""", w >= 820), w
                        page.unroute("**/api/system/*?minutes=*", simulated_light)
                    if title == "Netzwerk":
                        page.get_by_role("heading", name="Netzwerktopologie", level=2).wait_for()
                    if group == "System":
                        layout = page.locator(".systemLayout")
                        layout.wait_for()
                        columns = 1 if w < 800 else 3 if title == "Diagnose" and w >= 1160 else 2
                        assert layout.evaluate("""(el, count) =>
                            getComputedStyle(el).gridTemplateColumns.split(' ').length === count &&
                            el.clientWidth >= innerWidth * .85 &&
                            [...el.children].every(card => card.scrollWidth <= card.clientWidth + 1)
                        """, columns), (title, w)
                    if title in ("Licht und Timecode", "Audio und Funk"):
                        assert page.locator(".swShow, .radioPage").evaluate("""el =>
                            parseFloat(getComputedStyle(el).paddingLeft) >= 12 &&
                            el.scrollWidth <= el.clientWidth + 1""")
                    assert page.locator("main.workspace").evaluate("el => el.clientWidth >= innerWidth * .85"), (title,w)
                    if title == "Erwartungsmatrix":
                        assert page.locator(".matrix").evaluate("""el => {
                            const hint = el.previousElementSibling;
                            const copy = hint.previousElementSibling;
                            const gap = node => node.getBoundingClientRect().top - node.previousElementSibling.getBoundingClientRect().bottom;
                            return [el, hint, copy].every(node => gap(node) >= 12) &&
                                (innerWidth < 1440 || el.scrollWidth <= el.clientWidth + 1);
                        }"""), w
                    capture(f"{title}-{w}", w == 1440 or (w == 2560 and title in ("Netzwerk","Systemperformance","Erwartungsmatrix")))
            button("StageWatch").click()
            heading("Dashboard").wait_for()
    viewer = {"name": "ipad", "password": secrets.token_urlsafe(24), "role": "view"}
    assert page.request.post(address + "/api/users", data=viewer).ok
    tablet = browser.new_page(
        viewport={"width": 1180, "height": 820}, has_touch=True, is_mobile=True
    )
    tablet.on("pageerror", lambda e: errors.append(str(e)))
    assert tablet.request.post(address + "/api/login", data=viewer).ok
    def short_history(route):
        data = route.fetch().json()
        end = data["sample"]["stamp"]
        data["chart"] = [dict(stamp=end - 5 * (4-i), cpu=20, throughput=value)
                         for i, value in enumerate([20, 40, None, 50, 25])]
        data["sample"] = data["chart"][-1]
        route.fulfill(json=data)

    tablet.route("**/api/system/*?dashboard=true&minutes=5", short_history)
    tablet.goto(address)
    expect(tablet.locator("main[data-role=view] .foh-card")).to_have_count(4)
    expect(tablet.locator(".foh-trace")).to_have_count(2)
    trace = tablet.locator(".foh-throughput .foh-trace").get_attribute("d")
    assert trace.startswith("M0 ") and trace.count("M") == 2 and "L1000 " in trace, trace
    assert tablet.evaluate("typeof window.stagewatchDesktop") == "undefined"
    tablet.screenshot(path=output / "tablet-client-1180.png")
    button("Dashboard anpassen").click()
    button("Layout bearbeiten").click()
    button("Widget hinzufügen").click()
    button("Speichern").click()
    expect(page.locator(".sw-grid")).to_be_visible()
    page.reload()
    expect(page.locator(".sw-grid")).to_be_visible()
    capture("widget")
    expect(tablet.locator(".sw-grid")).to_be_visible(timeout=16000)
    assert not tablet.locator(".sw-edit").count()
    tablet.close()
    button("StageWatch").click()
    page.set_viewport_size(dict(width=1180, height=820))
    button("Produktion").click()
    button("Produktionen").click()
    current_production = page.locator('.productionList [aria-current="true"]')
    expect(current_production).to_have_count(1)
    expect(current_production).to_contain_text("Demo")
    expect(current_production).to_contain_text("Geöffnet")
    button("Neue Produktion").click()
    page.locator(".overlay h2").click()
    expect(page.locator(".overlay")).to_be_visible()
    page.mouse.click(4, 4)
    expect(page.locator(".overlay")).to_have_count(0)
    button("Neue Produktion").click()
    page.keyboard.press("Escape")
    expect(page.locator(".overlay")).to_have_count(0)
    button("Neue Produktion").click()
    check_dialog(".overlay > form", "production")
    page.locator("select[name=template]").select_option("karneval")
    button("Speichern").click()
    expect(page.get_by_label("Überwachung Karneval 2027")).to_have_value("draft")
    expect(current_production).to_have_count(1)
    expect(current_production).to_contain_text("Karneval 2027")
    expect(page.locator(".productionList .openProduction")).to_have_count(1)
    capture("production-current")
    expect(page.get_by_label("Aktive Produktion")).to_have_count(0)
    page.locator(".productionList .event").filter(has_text="Karneval 2027").get_by_role(
        "button", name="Öffnen", exact=True
    ).click()
    expect(page.get_by_label("Aktive Produktion")).to_have_count(0)
    expect(page.locator(".foh-row button").first).to_be_visible()
    check_alphabetical_order()
    expect(page.get_by_text("Entwurf · Keine Abfragen")).to_be_visible()
    capture("draft")
    button("Produktion").click()
    button("Integrationen").click()
    expect(page.get_by_text("Noch einzurichten", exact=False)).to_be_visible()
    previous = page.viewport_size
    for width in (1440, 820, 390):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.locator(".pendingDevices").evaluate("""grid =>
            grid.getBoundingClientRect().top - grid.previousElementSibling.getBoundingClientRect().bottom >= 12 &&
            [...grid.children].every(b => b.scrollWidth <= b.clientWidth + 1 &&
                b.lastElementChild.getBoundingClientRect().top > b.firstElementChild.getBoundingClientRect().bottom)
        """), width
        assert page.locator(".integrations").evaluate("""grid => {
            const cards = [...grid.querySelectorAll(".integrationItem")];
            const columns = cards.filter(c => c.offsetTop === cards[0].offsetTop).length;
            return (grid.clientWidth < 610 ? columns === 1 : columns >= 2) &&
                cards.every(c => c.scrollWidth <= c.clientWidth + 1);
        }"""), width
        capture(f"integrations-{width}")
    page.set_viewport_size(previous)
    page.get_by_role("button", name="Shure QLXD4 1 IP ergänzen", exact=True).click()
    expect(page.locator("input[name=host]")).to_be_visible()
    page.locator("form.wide > .row").first.locator("button").click()
    capture("pending-integrations")
    pid = int(page.evaluate("localStorage.production"))
    switches = []
    for i in range(2):
        response = page.request.post(f"{address}/api/devices", data=dict(
            production=pid, name=f"Testswitch {i}", trade="Netzwerk",
            host=f"192.168.10.{20+i}", checks=["M4250", "Ping"]))
        assert response.ok
        switches.append(response.json())
    panel = page.locator(".snmpAccess")
    panel.locator("summary").click()
    expect(panel.locator("form")).to_have_count(2)
    form = panel.locator("form").first
    form.get_by_label("Benutzername").fill("Test")
    expect(form.locator("select[name=protocol]")).to_have_value("SHA512")
    password = form.get_by_label("Authentifizierungspasswort")
    password.fill(secrets.token_hex(12))
    form.get_by_role("button", name="Speichern").click()
    expect(password).to_have_value("")
    form.get_by_role("button", name="Zugang entfernen").click()
    expect(form.get_by_role("status")).to_have_text("Kein Zugang hinterlegt")
    capture("snmp-access")
    panel.locator("summary").click()
    endpoint = page.request.post(f"{address}/api/devices", data=dict(
        production=pid, name="Testgerät Netzplan", trade="Video", instance="streamdeck:test-dock",
        switch=switches[0], switch_port="4", checks=["Ping", "Oberfläche"], host="192.168.10.31"))
    assert endpoint.ok
    deck_ids = []
    for label, parents in (("XL", [endpoint.json()]), ("Local", [])):
        deck = page.request.post(f"{address}/api/devices", data=dict(
            production=pid, name=f"Testdeck {label}", trade="Video",
            kind="Companion-Oberfläche", checks=["Oberfläche"],
            instance=f"streamdeck:test-{label}", dependencies=parents))
        assert deck.ok
        deck_ids.append(deck.json())
    button("Monitoring").click()
    button("Netzwerk").click()
    tree = page.locator(".topology")
    branch = tree.locator("article").filter(has_text="Testswitch 0")
    expect(branch.locator(".leaf > b")).to_have_text([f"P{i}" for i in range(1, 13)])
    expect(branch).to_contain_text("Testgerät Netzplan")
    expect(branch.locator(".leaf").filter(has_text="Testgerät Netzplan")).to_contain_text("P4")
    nested = branch.locator("li[data-link]").filter(has_text="Testgerät Netzplan").locator(".deckNode")
    expect(nested).to_have_count(1)
    expect(nested).to_contain_text("Testdeck XL")
    expect(nested).to_contain_text("Unbekannt")
    expect(tree.locator(".networkTree")).not_to_contain_text("Testdeck Local")
    expect(branch.locator(".switchNode")).to_contain_text("Testswitch 0")
    expect(tree.locator(".cableLine")).to_have_count(0)  # No LLDP in draft
    expect(tree.get_by_role("region", name="Netzwerkbaum")).to_be_visible()
    for width in (390, 1440):
        page.set_viewport_size(dict(width=width, height=900))
        assert tree.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        capture(f"topologie-{width}")
    page.set_viewport_size(previous)
    button("Produktion").click()
    button("Integrationen").click()
    for device_id in deck_ids:
        assert page.request.delete(f"{address}/api/devices/{device_id}").ok
    assert page.request.delete(f"{address}/api/devices/{endpoint.json()}").ok
    for switch in switches:
        assert page.request.delete(f"{address}/api/devices/{switch}").ok
    decoders = []
    for i in range(3):
        response = page.request.post(f"{address}/api/devices", data=dict(
            production=pid, name=f"Testdecoder {i}", trade="Video",
            host=f"192.168.10.{10+i}", checks=["Magewell"]))
        assert response.ok
        decoders.append(response.json())
    panel = page.locator(".magewellAccess")
    panel.locator("summary").click()
    forms = panel.locator("form")
    expect(forms).to_have_count(3)
    form = forms.first
    form.get_by_label("Benutzername").fill("Test")
    form.get_by_label("Passwort").fill("Test")
    form.get_by_role("button", name="Speichern").click()
    expect(form.get_by_label("Passwort")).to_have_value("")
    form.get_by_role("button", name="Zugang entfernen").click()
    expect(form.get_by_role("status")).to_have_text("Kein Zugang hinterlegt")
    capture("magewell-access")
    for decoder in decoders:
        assert page.request.delete(f"{address}/api/devices/{decoder}").ok
    button("Produktion").click()
    button("Geräte").click()
    rows = page.locator(".deviceList > button")
    expect(rows).to_have_count(45)
    expect(rows.filter(has_text="Haupt-MacBook")).to_have_count(0)
    expect(rows.filter(has_text="MacBook Licht")).to_have_count(1)
    expect(rows.filter(has_text="Art-Net-Timecode · Super Timecode Converter")).to_have_count(1)
    expect(rows.filter(has_text="Show Timer · ")).to_have_count(4)
    button("Produktion").click()
    button("Erwartungsmatrix").click()
    objects = page.locator(".matrix tbody label")
    expect(objects).to_have_count(45)
    page.locator(".phasebar button[title^='Weiter']").click()
    check_dialog(".ops .sheet", "phase")
    button("Schließen").click()
    page.locator(".matrix td button").first.click()
    check_dialog(".ops .sheet", "matrix")
    button("Schließen").click()
    expect(objects.filter(has_text="Haupt-MacBook")).to_have_count(0)
    added = page.request.post(f"{address}/api/devices", data=dict(
        name="Matrix Test", production=int(pid), trade="Test", kind="Timecode-Signal",
        checks=["MIDI-Timecode"]))
    assert added.ok
    objects.filter(has_text="Matrix Test").click()
    expect(button("Auswahl löschen (1)")).to_be_visible()
    assert page.request.delete(f"{address}/api/devices/{added.json()}").ok
    expect(objects).to_have_count(45)
    expect(button("Auswahl löschen (0)")).to_be_visible()
    button("Produktion").click()
    button("Geräte").click()
    rows.filter(has_text="Netgear AV M4250").first.click()
    switch_fields = page.locator('input[name="opt.ifIndices"]')
    expect(switch_fields).to_have_count(0)
    page.locator(".deviceOptions > summary").click()
    expect(switch_fields).to_have_count(0)
    page.get_by_text("Erweiterte Switch-Einstellungen", exact=True).click()
    expect(switch_fields).to_be_visible()
    page.locator("form.wide > .row").first.locator("button").click()
    rows.filter(has_text="Show Timer · iPad 1").click()
    expect(page.locator("form.wide input[name=name]")).to_have_value("iPad 1")
    page.locator("form.wide > .row").first.locator("button").click()
    page.evaluate("window.scrollTo(0,0)")
    capture("compact")
    rows.nth(12).click()
    page.locator(".deviceOptions summary").first.click()
    check_dialog("form.wide", "device")
    page.locator("form.wide > .row").first.locator("button").click()
    button("Benutzermenü").click()
    button("Alarme und Test").click()
    check_dialog(".alarmSettings .alarmCard", "alarms")
    button("Kritischer Fehler").click()
    check_dialog(".criticalOverlay .alarmCard", "critical")
    page.keyboard.press("Escape")
    expect(page.locator(".criticalOverlay")).to_have_count(0)
    # Reproduce an active informational alarm while editing the long draft list.
    page.evaluate("""() => {
        const banner = document.createElement('div')
        banner.className = 'banner info'
        banner.id = 'test-banner'
        banner.textContent = 'Information · Elgato Network Dock 1 · Netzwerk'
        document.querySelector('main.workspace').prepend(banner)
    }""")
    for width in (1440, 820):
        page.set_viewport_size(dict(width=width, height=720))
        page.evaluate("window.scrollTo(0, 380)")
        page.wait_for_function("""() => {
            const header = document.querySelector('header.topline').getBoundingClientRect()
            const banner = document.querySelector('#test-banner').getBoundingClientRect()
            return scrollY > 300 && Math.abs(header.top) < 1 && Math.abs(banner.top-header.bottom-10) < 1
        }""")
        capture(f"banner-{width}")
        rows.nth(12).evaluate("el => el.click()")
        page.locator("form.wide").wait_for()
        assert page.evaluate("""() => {
            const b = document.querySelector('#test-banner').getBoundingClientRect()
            return !!document.elementFromPoint(innerWidth/2, b.top+6)?.closest('.overlay')
              && !!document.elementFromPoint(innerWidth/2, 8)?.closest('.overlay')
              && getComputedStyle(document.documentElement).overflowY === 'hidden'
        }""")
        capture(f"popup-{width}")
        expect(page.locator(".checkGrid")).to_be_hidden()
        page.locator(".manualChecks > summary").click()
        grid = page.locator(".checkGrid")
        grid.scroll_into_view_if_needed()
        assert grid.evaluate("""el => el.scrollWidth <= el.clientWidth &&
            !Array.from(el.closest('form').querySelector('.optionFields .pair').childNodes)
              .some(n => n.nodeType === 3 && n.textContent.trim() === '0')""")
        capture(f"checks-{width}")
        if width == 1440:
            page.locator(".deviceOptions summary").first.click()
            assert page.locator("form.wide").evaluate("""el => {
                el.scrollTop = el.scrollHeight
                const top = el.firstElementChild.getBoundingClientRect()
                const bottom = el.lastElementChild.getBoundingClientRect()
                return top.top >= 0 && bottom.bottom <= innerHeight && top.bottom < bottom.top
            }""")
        page.locator("form.wide > .row").first.locator("button").click()
        expect(page.locator("form.wide")).to_have_count(0)
        assert page.evaluate("scrollY > 300")
    page.evaluate("document.querySelector('#test-banner').remove(); window.scrollTo(0,0)")
    page.set_viewport_size(dict(width=1180,height=820))
    button("Automatisch einrichten").click()
    expect(page.get_by_text("Aktiviere die Produktion",exact=False)).to_be_visible()
    page.mouse.click(4, 4)
    expect(page.locator("dialog.setupPanel")).not_to_be_visible()
    # Temporary production with no IPs, server URLs or activated checks.
    assert page.request.post(f"{address}/api/mode/{pid}?value=active").ok
    expect(page.get_by_text("Entwurf · Keine Abfragen")).to_have_count(0)
    rows.filter(has_text="Stream Deck XL").first.click()
    expect(button("Surfaces laden")).to_be_visible()
    expect(page.locator("input[name=instance]")).to_be_hidden()
    capture("surface-choice")
    page.locator("form.wide > .row").first.locator("button").click()
    rows.filter(has_text="NDI · QLab 1").first.click()
    button("NDI-Sender suchen").click()
    expect(page.get_by_text("Keine eindeutigen Sender gefunden.", exact=False)).to_be_visible()
    capture("ndi-picker")
    page.locator("form.wide > .row").first.locator("button").click()
    button("Automatisch einrichten").click()
    discovery = page.get_by_label("Netzsuche jede Minute")
    discovery.click()
    expect(discovery).to_be_checked()
    discovery.click()
    expect(discovery).not_to_be_checked()
    button("Automatische Einrichtung starten").click()
    expect(page.get_by_text("45 Geräte geprüft",exact=False)).to_be_visible()
    expect(page.get_by_text("Keine Netzwerkantwort",exact=False)).to_be_visible()
    page.locator("dialog.setupPanel details").first.locator("summary").click()
    check_dialog("dialog.setupPanel", "setup")
    page.locator("dialog.setupPanel details").first.locator("summary").click()
    capture("auto-setup")
    button("Erneut prüfen").click()
    # The previous report stays visible while the next run prevents closing.
    expect(button("Einrichtung schließen")).to_be_enabled()
    expect(page.get_by_text("0 Änderungen gespeichert",exact=False)).to_be_visible()
    page.mouse.click(4, 4)
    expect(page.locator("dialog.setupPanel")).not_to_be_visible()
    # Exercise the local credential editor without contacting the real QLab.
    from unittest.mock import patch
    from backend import show, qlab_access
    import time

    observed = threading.Event()
    async def workspace_fixture(host, options, key):
        qlab_access.observed[key] = ("ws-test", "Testshow", time.monotonic())
        observed.set()
        return show.reading("ok", "ok", Workspace="Testshow")

    with patch.object(show, "qlab", workspace_fixture):
        qid = page.request.post(f"{address}/api/devices", data=dict(
            name="OSC Test", production=int(pid), trade="Test", host="127.0.0.1",
            checks=["QLab OSC"])).json()
        rows.filter(has_text="OSC Test").first.click()
        assert observed.wait(8), "Test-Workspace fehlt"
        button("Status aktualisieren").click()
        secret = page.get_by_label("Vierstelliger Passcode")
        expect(secret).to_be_visible()
        secret.fill("0123")
        assert secret.get_attribute("name") is None
        button("Passcode speichern").click()
        expect(button("Passcode entfernen")).to_be_visible()
        expect(secret).to_have_value("")
        previous = page.viewport_size
        for width in (1180, 820, 390):
            page.set_viewport_size({"width":width, "height":844})
            button("Passcode speichern").scroll_into_view_if_needed()
            assert page.locator(".qlabAccess").evaluate("""el => {
                const box = s => el.querySelector(s).getBoundingClientRect()
                return el.scrollWidth <= el.clientWidth + 1
                  && box(".qlabActions").top - box("input").bottom >= 12
                  && box("[role=status]").top - box(".qlabActions").bottom >= 10
            }"""), width
            capture(f"qlab-passcode-{width}")
        page.set_viewport_size(previous)
        button("Passcode entfernen").click()
        expect(button("Passcode entfernen")).to_have_count(0)
        page.locator("form.wide > .row").first.locator("button").click()
        assert page.request.delete(f"{address}/api/devices/{qid}").ok
    # No MIDI UID or receiver. Feed the isolated dashboard a final packet.
    device = page.request.post(f"{address}/api/devices", data=dict(
        name="MTC Test", production=int(pid), trade="Test", kind="Timecode-Signal",
        checks=["MIDI-Timecode"], options={"tc_group":"Test"})).json()
    art = page.request.post(f"{address}/api/devices", data=dict(
        name="Art Test", production=int(pid), trade="Test", kind="Timecode-Signal",
        checks=["ArtTimeCode"], options={"tc_group":"Test"})).json()
    path = f"**/api/show/timecode/{pid}"
    page.route(path, lambda route: route.fulfill(json=[dict(
        id=device, name="MIDI-Timecode", metrics=dict(
            timecode="01:23:45:12", rate=1, frames=125637, received=100, lost=True, Hinweis="Empfang unterbrochen")),
        dict(id=art, name="ArtTimeCode", metrics=dict(
            timecode="01:23:45:11", rate=1, frames=125636, received=99, lost=True, Hinweis="Empfang unterbrochen"))]))
    button("StageWatch").click()
    expect(page.locator(".foh-timecode output")).to_have_text("01:23:45:12")
    expect(page.locator(".foh-timecode > span > span")).to_have_text("MTC · Letzter Stand")
    expect(page.locator(".foh-timecode strong")).to_have_text("Δ +1 F")
    capture("timecode-end")
    button("Monitoring").click()
    button("Licht und Timecode").click()
    expect(page.locator(".showGrid output").first).to_be_visible()
    expect(page.locator(".swShow")).not_to_contain_text("null")
    # Isolated fixture with no live sockets or multicast membership.
    from backend import light_agent, telemetry

    async def station_fixture(*args):
        return telemetry.sample("ok", "ok", "ok", Agent="Läuft", maNet=dict(
            show="Testshow_Abendveranstaltung_2027", session="Lichtplatz",
            admin="ok", traffic="ok"), sysmonVia="Agent", sysmon=dict(
                monitor="received", session="12:10:11 Lichtpult-Hauptrechner-Produktionsnetz",
                parameters="12:11:12 1024", login="12:11:13 in", jump="12:11:14 1 13"))

    with patch.object(light_agent, "probe", station_fixture), patch.object(light_agent, "reconcile"):
        ma = page.request.post(f"{address}/api/devices", data=dict(
            name="MA Test", production=int(pid), trade="Test", kind="Lokale Anwendung",
            host="192.168.10.2", options={"listen_ip":"192.168.10.1"}, checks=["Agent · grandMA3"])).json()
        expect(page.locator(".maHistory").first).to_contain_text("Testshow_Abendveranstaltung_2027")
        expect(page.locator(".maHistory").last).to_contain_text("1024")
        previous = page.viewport_size
        for width in (1440, 820, 390):
            page.set_viewport_size({"width":width, "height":900})
            page.locator(".maHistory").first.evaluate("el => el.scrollIntoView({block:'center'})")
            assert page.locator(".maHistory").evaluate_all("""nodes => nodes.every(el =>
                el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1 &&
                ["Left","Right","Top","Bottom"].every(side =>
                  parseFloat(getComputedStyle(el)["padding"+side]) >= 12))"""), width
            if width == 1440:
                assert page.locator(".maHistory").first.locator("dd").first.evaluate(
                    "el => el.clientHeight < 1.5 * parseFloat(getComputedStyle(el).lineHeight)")
            capture(f"station-{width}")
        page.set_viewport_size(previous)
        assert page.request.delete(f"{address}/api/devices/{ma}").ok
    previous = page.viewport_size
    for width in (1440, 820, 435, 390):
        page.set_viewport_size({"width": width, "height": 844})
        assert page.locator(".swShow, .showGrid article, .showGrid output").evaluate_all(
            "nodes => nodes.every(el => el.scrollWidth <= el.clientWidth + 1)"
        ), width
        capture(f"timecode-layout-{width}")
    page.set_viewport_size(previous)
    button("StageWatch").click()
    button("Online").click()
    assert page.evaluate("""() => {
        const cells = [...document.querySelectorAll('.foh-row > span:nth-child(2)')]
        const green = getComputedStyle(document.querySelector('.foh-card.ok strong')).color
        const labels = cells.map(cell => cell.textContent.trim())
        return labels.length === Number(document.querySelector('.foh-card.ok strong').textContent)
            && cells.every(cell => getComputedStyle(cell).color === green
                && getComputedStyle(cell.querySelector('i')).backgroundColor === green)
            && labels.every((label, i) => ['Online','Läuft','Modul verbunden','Verbunden'].includes(label)
                || (label === 'Erreichbar' && cells[i].parentElement.textContent.includes('Swissonic Stage Router')))
    }""")
    capture("online-filter")
    button("Online").click()
    page.unroute(path)
    expect(page.locator(".foh-timecode output")).to_have_text("--:--:--:--")
    assert page.request.delete(f"{address}/api/devices/{device}").ok
    assert page.request.delete(f"{address}/api/devices/{art}").ok
    button("Produktion").click()
    button("Geräte").click()
    assert page.request.post(f"{address}/api/mode/{pid}?value=draft").ok
    expect(page.get_by_text("Entwurf · Keine Abfragen")).to_be_visible()
    button("Technische Ansicht").click()
    expect(page.get_by_label("Gruppieren")).to_be_visible()
    button("Companion und Show-Timer").click()
    expect(page.locator('input[name="timer"]')).to_be_visible()
    check_dialog("form.connections", "connections")
    expect(page.locator("form.wide fieldset")).to_have_count(0)
    button("Speichern").click()
    expect(page.locator("form.wide")).to_have_count(0)
    button("Kompaktansicht").click()
    button("Gerät hinzufügen").click()
    name = page.locator("form.wide input[name=name]")
    name.fill("Licht-Mac")
    link = page.get_by_label("grandMA3 und DMX-Key automatisch verknüpfen")
    link.check()
    receiver = page.locator('input[name="opt.listen_ip"]')
    expect(receiver).to_have_count(0)
    capture("light-agent")
    page.locator(".deviceOptions summary").first.click()
    override = page.get_by_label("Empfangsadresse für den Licht-Agenten manuell festlegen")
    override.check()
    expect(receiver).to_be_visible()
    override.uncheck()
    expect(receiver).to_have_count(0)
    page.locator(".deviceOptions summary").first.click()
    link.uncheck()
    name.fill("Schallpegel Schorsch")
    expect(page.locator(".checkChoice strong")).to_have_text("Automatisch · Mac-Prozess")
    expect(page.locator("input[name=host]")).to_have_count(0)
    name.fill("Multiview")
    expect(page.locator(".checkChoice strong")).to_have_text("Automatisch · Mac-Prozess")
    expect(page.locator("input[name=host]")).to_have_count(0)
    name.fill("BirdDog PLAY 3")
    expect(page.locator("input[name=trade]")).to_have_value("Video")
    choice = page.locator(".checkChoice strong")
    expect(choice).to_have_text("Automatisch · BirdDog, Ping")
    expect(page.locator("input[name=host]")).to_be_visible()
    page.locator('select[name="opt.decoderVia"]').select_option("companion")
    expect(page.locator("input[name=instance]")).to_be_visible()
    expect(page.locator("input[name=host]")).to_be_hidden()
    name.fill("Sony Alpha 7 IV 3")
    expect(choice).to_have_text("Automatisch · Sony")
    expect(page.locator("input[name=host], input[name=expected], input[name=port]")).to_have_count(0)
    capture("auto-sony")
    name.fill("Hisense Smart TV")
    expect(page.locator("input[name=expected]")).to_be_visible()
    name.fill("Shure QLXD4 7")
    expect(page.locator('input[name="opt.shure_port"]')).to_be_visible()
    expect(page.locator("input[name=instance]")).to_have_count(0)
    capture("auto-shure")
    name.fill("Testgerät 47")
    expect(page.locator("input[name=trade]")).to_have_value("")
    expect(page.locator("select[name=kind]")).to_be_hidden()
    expect(page.locator('select[name="segment"]')).to_have_count(0)
    capture("quick-add")
    button("Speichern").click()
    expect(rows).to_have_count(46)
    page.get_by_label("Gerät suchen").fill("Testgerät 47")
    expect(rows).to_have_count(1)
    rows.first.click()
    page.locator("input[name=host]").fill("192.0.2.47")
    expect(choice).to_have_text("Automatisch · Ping")
    page.locator(".manualChecks > summary").click()
    page.locator('.checkGrid input[value="TCP"]').check()
    expect(page.locator('input[name=port]')).to_be_visible()
    button("Automatik verwenden").click()
    expect(page.locator('input[name=port]')).to_have_count(0)
    button("Speichern").click()
    expect(page.locator("form.wide")).to_have_count(0)
    expect(page.get_by_label("Gerät suchen")).to_have_value("Testgerät 47")
    page.get_by_label("Gerät suchen").fill("192.0.2.47")
    expect(rows).to_have_count(1)
    rows.first.click()
    expect(choice).to_have_text("Eingerichtet · Ping")
    expect(page.locator('.checkGrid input[value="Ping"]')).to_be_checked()
    name.fill("BirdDog PLAY 47")
    expect(choice).to_have_text("Eingerichtet · Ping")
    name.fill("Testgerät 47")
    button("Speichern").click()
    expect(page.locator("form.wide")).to_have_count(0)
    # Draft only. No datagrams or codes in screenshots.
    paired = page.request.post(f"{address}/api/devices", data=dict(
        name="Kopplungstest", production=int(pid), trade="Licht", kind="Rechner",
        host="10.0.0.4", checks=["Ping"], options={"lightAgent":"1", "listen_ip":"10.0.0.5"}))
    assert paired.ok
    page.get_by_label("Gerät suchen").fill("10.0.0.4")
    rows.filter(has_text="grandMA3 onPC").click()
    expect(page.locator('select[name="opt.maNet"]')).to_be_visible()
    expect(page.locator('select[name="opt.maSysmon"]')).to_have_count(0)
    expect(page.locator("form.wide input[name=host]")).to_have_value("10.0.0.4")
    expect(page.locator('form.wide input[name=host]')).to_be_hidden()
    expect(page.locator('form.wide input[name="opt.listen_ip"]')).to_have_count(0)
    capture("light-linked")
    page.locator("form.wide > .row").first.locator("button").click()
    page.get_by_label("Gerät suchen").fill("Kopplungstest")
    rows.filter(has_text="Kopplungstest").first.click()
    expect(page.locator('form.wide input[name="opt.listen_ip"]')).to_have_count(0)
    button("Codevergleich starten").scroll_into_view_if_needed()
    capture("light-pair")
    # Keep the draft isolated. No listener or genuine pairing during browser tests.
    pair_path = "**/api/light-pair/*/*"
    def comparison(route):
        status = "idle" if route.request.url.endswith("/cancel") else "compare"
        route.fulfill(json=dict(status=status, code="A7P4X", remaining=87, ready=False))
    page.route(pair_path, comparison)
    button("Codevergleich starten").click()
    expect(page.get_by_text("A7P4X")).to_be_visible()
    expect(button("Code stimmt überein")).to_be_disabled()
    button("Abbrechen").click()
    expect(button("Codevergleich starten")).to_be_visible()
    page.unroute(pair_path)
    page.locator("form.wide > .row").first.locator("button").click()
    button("StageWatch").click()
    server.should_exit = True
    expect(page.get_by_text("Serververbindung verloren", exact=False)).to_be_visible(
        timeout=9000
    )
    capture("offline")
    print("Geprüfte Größen", SIZES, "Fehler", errors, flush=True)
    assert not errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome")
    parser.add_argument("--out", type=Path, default=Path("dist/screens"))
    opts = parser.parse_args()
    opts.out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as work, socket.socket() as sock, sync_playwright() as pw:
        os.environ["STAGEWATCH_DISABLE_DISCOVERY"]="1"
        os.environ["STAGEWATCH_DB"] = str(Path(work) / "test.sqlite")
        sock.bind(("127.0.0.1", 0))
        url = "http://127.0.0.1:" + str(sock.getsockname()[1])
        server = uvicorn.Server(
            uvicorn.Config(
                "backend.main:app",
                proxy_headers=False,
                log_level="warning",
                access_log=False,
            )
        )
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        browser = pw.chromium.launch(
            headless=True,
            executable_path=opts.chrome,
            chromium_sandbox=bool(opts.chrome),
            args=["--disable-background-networking"],
        )
        try:
            for _ in range(100):
                if server.started:
                    break
                thread.join(0.05)
            assert server.started
            verify(browser, url, opts.out, server)
        finally:
            browser.close()
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    main()
