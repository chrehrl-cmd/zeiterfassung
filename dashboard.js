/* Zeiterfassung Dashboard – Logik (Jahr frei wählbar, österr. Feiertage, Wochen-Eintrag, Excel-Export) */
(function () {
  "use strict";

  var TAGESATZ = 8;          // Soll-Wochenstunden 40 / 5
  var URLAUB = 30;           // Urlaubstage/Jahr
  var eintraege = {};        // "YYYY-MM-DD" -> {start, end, pause, status, bemerkung}
  var MITTAGSPAUSE = 30;     // Preset für die Mittagspause in Minuten
  var anweisung = "";        // Anweisung vom Sammeldashboard (Popup beim Öffnen)
  var anweisungGelesen = "";  // zuletzt bestätigte Anweisung

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function iso(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function parseISO(s) { var p = s.split("-"); return new Date(+p[0], +p[1] - 1, +p[2]); }

  // Ostersonntag nach Meeus-Computus (gregorianisch)
  function ostern(jahr) {
    var a = jahr % 19, b = Math.floor(jahr / 100), c = jahr % 100;
    var d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25);
    var g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30;
    var i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7;
    var m = Math.floor((a + 11 * h + 22 * l) / 451);
    var monat = Math.floor((h + l - 7 * m + 114) / 31);
    var tag = ((h + l - 7 * m + 114) % 31) + 1;
    return new Date(jahr, monat - 1, tag);
  }

  function feiertage(jahr) {
    var o = ostern(jahr);
    function add(tage) { var d = new Date(o); d.setDate(d.getDate() + tage); return d; }
    return [
      [new Date(jahr, 0, 1), "Neujahr"],
      [new Date(jahr, 0, 6), "Heilige Drei Könige"],
      [add(1), "Ostermontag"],
      [new Date(jahr, 4, 1), "Staatsfeiertag"],
      [add(39), "Christi Himmelfahrt"],
      [add(50), "Pfingstmontag"],
      [add(60), "Fronleichnam"],
      [new Date(jahr, 7, 15), "Mariä Himmelfahrt"],
      [new Date(jahr, 9, 26), "Nationalfeiertag"],
      [new Date(jahr, 10, 1), "Allerheiligen"],
      [new Date(jahr, 11, 8), "Mariä Empfängnis"],
      [new Date(jahr, 11, 25), "Christtag"],
      [new Date(jahr, 11, 26), "Stefanitag"]
    ];
  }

  function istFeiertag(d, fts) {
    var s = iso(d);
    return fts.some(function (f) { return iso(f[0]) === s; });
  }
  function istWerktag(d) { var w = d.getDay(); return w >= 1 && w <= 5; }
  function wochentag(d) { return ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"][d.getDay()]; }

  function arbeitszeit(e) {
    if (!e || !e.start || !e.end) return "";
    var s = e.start.split(":"), en = e.end.split(":");
    var minuten = (+en[0]) * 60 + (+en[1]) - ((+s[0]) * 60 + (+s[1]));
    if (minuten < 0) minuten += 24 * 60; // Nacht-Schicht
    return Math.round((minuten - (parseFloat(e.pause) || 0)) / 60 * 100) / 100;
  }

  function monatsStats(jahr, monat, fts) {
    var tage = new Date(jahr, monat + 1, 0).getDate();
    var ist = 0, gearbeitet = 0, urlaub = 0, krank = 0, feiertage = 0, ueber = 0, unter = 0, werktageSoll = 0;
    for (var t = 1; t <= tage; t++) {
      var d = new Date(jahr, monat, t);
      var key = iso(d), e = eintraege[key] || {};
      var ft = istFeiertag(d, fts), wd = istWerktag(d);
      var status = ft ? (e.status || "F") : (e.status || "");
      var az = arbeitszeit(e);
      var worked = az !== "";
      // Arbeiten an Feiertagen möglich: gearbeiteter Feiertag zählt als Werktag und nicht als frei
      if (wd && (!ft || worked)) werktageSoll++;
      if (status === "U" && wd && !ft) { urlaub++; werktageSoll--; }
      if (status === "K" && wd && !ft) { krank++; werktageSoll--; }
      if (ft && !worked) feiertage++;
      if (worked) {
        ist += az; gearbeitet++;
        if (az > 8) ueber += az - 8; else unter += az - 8;
      }
    }
    var soll = werktageSoll * TAGESATZ;
    return { ist: Math.round(ist * 100) / 100, soll: soll, differenz: Math.round((ist - soll) * 100) / 100,
             gearbeitet: gearbeitet, urlaub: urlaub, krank: krank, feiertage: feiertage,
             ueber: Math.round(ueber * 100) / 100, unter: Math.round(unter * 100) / 100 };
  }

  function gesamtStats(jahr, fts) {
    var g = { ist: 0, soll: 0, urlaub: 0, krank: 0, feiertage: 0, ueber: 0, unter: 0 };
    for (var m = 0; m < 12; m++) {
      var s = monatsStats(jahr, m, fts);
      g.ist += s.ist; g.soll += s.soll; g.urlaub += s.urlaub; g.krank += s.krank;
      g.feiertage += s.feiertage; g.ueber += s.ueber; g.unter += s.unter;
    }
    g.ist = Math.round(g.ist * 100) / 100; g.differenz = Math.round((g.ist - g.soll) * 100) / 100;
    g.saldo = Math.round((g.ueber + g.unter) * 100) / 100;
    g.resturlaub = URLAUB - g.urlaub;
    return g;
  }

  // kumulierter Saldo (Ist-Soll) aller Monate VOR dem gewählten Monat – wird in Folgemonate übernommen
  function saldoVorMonat(jahr, monat, fts) {
    var sum = 0;
    for (var m = 0; m < monat; m++) sum += monatsStats(jahr, m, fts).differenz;
    return Math.round(sum * 100) / 100;
  }

  // ---------- Persistenz: dashboard-daten.json im Dashboard-Ordner ----------
  function currentUser() { return document.getElementById("userSelect").value || "gruender1"; }
  function datenDatei() { return "dashboard-daten-" + currentUser() + ".json"; }
  function jahr() { return parseInt(document.getElementById("jahr").value, 10) || 2027; }
  function storageKey() { return "zeiterfassung_daten_" + currentUser() + "_" + jahr(); }
  function packDaten() { return JSON.stringify({ user: currentUser(), jahr: jahr(), eintraege: eintraege, anweisung: anweisung, anweisungGelesen: anweisungGelesen }, null, 1); }

  function idbOpen() {
    return new Promise(function (res, rej) {
      if (typeof indexedDB === "undefined") return rej(new Error("no idb"));
      var rq = indexedDB.open("zeiterfassung-db", 1);
      rq.onupgradeneeded = function () { rq.result.createObjectStore("handles"); };
      rq.onsuccess = function () { res(rq.result); };
      rq.onerror = function () { rej(rq.error); };
    });
  }
  function idbGetHandle() {
    return idbOpen().then(function (db) {
      return new Promise(function (res) {
        var tx = db.transaction("handles", "readonly");
        var rq = tx.objectStore("handles").get("datenDatei");
        rq.onsuccess = function () { res(rq.result || null); };
        rq.onerror = function () { res(null); };
      });
    });
  }
  function idbSetHandle(h) {
    return idbOpen().then(function (db) {
      return new Promise(function (res) {
        var tx = db.transaction("handles", "readwrite");
        tx.objectStore("handles").put(h, "datenDatei");
        tx.oncomplete = function () { res(); };
        tx.onerror = function () { res(); };
      });
    });
  }
  async function schreibeInDatei() {
    var h = await idbGetHandle();
    if (!h || typeof h.createWritable !== "function") return false;
    try {
      var perm = await h.queryPermission({ mode: "readwrite" });
      if (perm !== "granted") perm = await h.requestPermission({ mode: "readwrite" });
      if (perm !== "granted") return false;
      var w = await h.createWritable();
      await w.write(packDaten());
      await w.close();
      return true;
    } catch (e) { return false; }
  }
  async function ladeAusDatei() {
    var h = await idbGetHandle();
    if (!h || typeof h.getFile !== "function") return null;
    try {
      var perm = await h.queryPermission({ mode: "read" });
      if (perm !== "granted") perm = await h.requestPermission({ mode: "read" });
      if (perm !== "granted") return null;
      var f = await h.getFile();
      var data = JSON.parse(await f.text());
      return data && data.eintraege ? data : null;
    } catch (e) { return null; }
  }
  async function dateiWaehlenSpeichern() {
    if (typeof showSaveFilePicker !== "function") return false;
    try {
      var h = await showSaveFilePicker({
        suggestedName: datenDatei(),
        types: [{ description: "JSON", accept: { "application/json": [".json"] } }]
      });
      await idbSetHandle(h);
      return await schreibeInDatei();
    } catch (e) { return false; }
  }
  function ladeLokal() {
    try {
      if (typeof localStorage !== "undefined") {
        var raw = localStorage.getItem(storageKey());
        if (raw) { var d = JSON.parse(raw); eintraege = d.eintraege || {}; }
      }
    } catch (e) { }
  }
  function speichereEintraege() {
    try { if (typeof localStorage !== "undefined") localStorage.setItem(storageKey(), packDaten()); } catch (e) { }
    schreibeInDatei();
  }
  function setDaten(data) {
    eintraege = data.eintraege || {};
    anweisung = data.anweisung || "";
    anweisungGelesen = data.anweisungGelesen || "";
    if (data.jahr) document.getElementById("jahr").value = data.jahr;
    try { if (typeof localStorage !== "undefined") localStorage.setItem(storageKey(), packDaten()); } catch (e) { }
  }

  // Anweisungs-Popup: erscheint, wenn eine neue Anweisung vom Sammeldashboard vorliegt
  function checkAnweisung() {
    var modal = document.getElementById("anweisungModal");
    if (anweisung && anweisung !== anweisungGelesen) {
      document.getElementById("anweisungText").textContent = anweisung;
      modal.style.display = "block";
    } else {
      modal.style.display = "none";
    }
  }

  // ---------- DOM ----------
  var jahrInput = document.getElementById("jahr");
  var monatSelect = document.getElementById("monat");
  var monateNamen = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];

  function fuelleMonate() {
    monatSelect.innerHTML = "";
    monateNamen.forEach(function (n, i) {
      var o = document.createElement("option"); o.value = i; o.textContent = n; monatSelect.appendChild(o);
    });
  }

  function renderKarten() {
    var y = jahr(), fts = feiertage(y);
    var k = document.getElementById("karten");
    var m = monatsStats(y, parseInt(monatSelect.value, 10), fts);
    var g = gesamtStats(y, fts);
    k.innerHTML = "";
    [
      ["Ist-Stunden (Monat)", m.ist.toFixed(1) + " h"],
      ["Soll-Stunden (Monat)", m.soll.toFixed(1) + " h"],
      ["Differenz (Monat)", m.differenz.toFixed(1) + " h"],
      ["Saldo aus Vormonaten", saldoVorMonat(y, parseInt(monatSelect.value, 10), fts).toFixed(1) + " h"],
      ["Ist-Stunden (Jahr)", g.ist.toFixed(1) + " h"],
      ["Resturlaub", g.resturlaub + " Tage"]
    ].forEach(function (p) {
      var d = document.createElement("div");
      d.className = "karte";
      d.innerHTML = '<div class="wert">' + p[1] + '</div><div class="titel">' + p[0] + "</div>";
      k.appendChild(d);
    });
  }

  function tageZeile(d, fts) {
    var key = iso(d), e = eintraege[key] || {};
    var ft = istFeiertag(d, fts), wd = istWerktag(d);
    var status = ft ? (e.status || "F") : (e.status || ""); // Feiertag: Status F vorausgewählt, aber änderbar (Arbeiten möglich)
    var az = arbeitszeit(e);
    var tr = document.createElement("tr");
    if (ft) tr.className = "feiertag"; else if (!wd) tr.className = "wochenende";
    tr.innerHTML =
      "<td>" + pad(d.getDate()) + "." + pad(d.getMonth() + 1) + ".</td>" +
      "<td>" + wochentag(d) + "</td>" +
      '<td><input data-f="start" value="' + (e.start || "") + '" placeholder="HH:MM"></td>' +
      '<td><input data-f="end" value="' + (e.end || "") + '" placeholder="HH:MM"></td>' +
      '<td><input data-f="pause" type="number" min="0" max="720" value="' + (e.pause === undefined || e.pause === null ? MITTAGSPAUSE : e.pause) + '"></td>' +
      "<td>" + (az === "" ? "" : az.toFixed(2)) + "</td>" +
      '<td><select data-f="status">' +
      '<option value=""' + (status === "" ? " selected" : "") + ">–</option>" +
      '<option value="F"' + (status === "F" ? " selected" : "") + ">F</option>" +
      '<option value="U"' + (status === "U" ? " selected" : "") + ">U</option>" +
      '<option value="K"' + (status === "K" ? " selected" : "") + ">K</option>" +
      '<option value="D"' + (status === "D" ? " selected" : "") + ">D</option>" +
      '<option value="S"' + (status === "S" ? " selected" : "") + ">S</option>" +
      "</select></td>" +
      "<td>" + (ft ? "Ja" : "") + "</td>" +
      '<td><button class="klein vortagBtn" title="Letzten Eintrag mit Zeiten übernehmen">⎘</button></td>' +
      '<td><input data-f="bemerkung" value="' + (e.bemerkung || "") + '" style="width:90px"></td>';
    (function (k) {
      tr.querySelectorAll("input,select").forEach(function (inp) {
        if (inp.dataset.f === "start" || inp.dataset.f === "end") {
          inp.addEventListener("input", function () {
            var v = inp.value.replace(/[^0-9]/g, "").slice(0, 4);
            inp.value = v.length > 2 ? v.slice(0, 2) + ":" + v.slice(2) : v;
          });
        }
        inp.addEventListener("change", function () {
          eintraege[k] = eintraege[k] || {};
          eintraege[k][inp.dataset.f] = inp.value;
          speichereEintraege();
          renderAll();
        });
      });
      var vb = tr.querySelector(".vortagBtn");
      if (vb) vb.addEventListener("click", function () { uebernimmVortag(k); });
    })(key);
    return tr;
  }

  function renderTabelle() {
    var y = jahr(), m = parseInt(monatSelect.value, 10), fts = feiertage(y);
    document.getElementById("monatstitle").textContent = "Tageserfassung – " + monateNamen[m] + " " + y + " (zweispaltig)";
    var links = document.querySelector("#tageLinks tbody");
    var rechts = document.querySelector("#tageRechts tbody");
    links.innerHTML = ""; rechts.innerHTML = "";
    var tage = new Date(y, m + 1, 0).getDate();
    var haelfte = Math.ceil(tage / 2);
    for (var t = 1; t <= tage; t++) {
      var d = new Date(y, m, t);
      var tr = tageZeile(d, fts);
      if (t <= haelfte) links.appendChild(tr); else rechts.appendChild(tr);
    }
  }

  // „⎘": übernimmt den letzten Tag VOR dem gewählten Tag, an dem manuell Zeiten eingetragen wurden
  function uebernimmVortag(key) {
    var d = parseISO(key);
    for (var i = 1; i <= 370; i++) {
      d.setDate(d.getDate() - 1);
      var prev = eintraege[iso(d)];
      if (prev && prev.start && prev.end) {
        eintraege[key] = { start: prev.start, end: prev.end, pause: prev.pause, bemerkung: prev.bemerkung };
        speichereEintraege();
        renderAll();
        return;
      }
    }
  }

  function renderSaldo() {
    var g = gesamtStats(jahr(), feiertage(jahr()));
    var k = document.getElementById("saldoKarten");
    k.innerHTML = "";
    [
      ["+ Stunden (Jahr)", "+" + g.ueber.toFixed(1) + " h", "#2E7D32"],
      ["− Stunden (Jahr)", g.unter.toFixed(1) + " h", "#C00000"],
      ["Saldo gesamt (kumuliert)", g.saldo.toFixed(1) + " h", "#1F4E78"]
    ].forEach(function (p) {
      var d = document.createElement("div");
      d.className = "karte";
      d.innerHTML = '<div class="wert" style="color:' + p[2] + '">' + p[1] + '</div><div class="titel">' + p[0] + "</div>";
      k.appendChild(d);
    });
  }

  function renderChart() {
    var y = jahr(), fts = feiertage(y);
    var cv = document.getElementById("chart"), ctx = cv.getContext("2d");
    var w = cv.width = cv.offsetWidth * 2, h = cv.height = 220 * 2;
    ctx.clearRect(0, 0, w, h);
    var daten = [], max = 1;
    for (var m = 0; m < 12; m++) {
      var s = monatsStats(y, m, fts);
      daten.push({ name: monateNamen[m].slice(0, 3), ist: s.ist, soll: s.soll });
      max = Math.max(max, s.ist, s.soll);
    }
    var balken = w / 12;
    daten.forEach(function (d, i) {
      var x = i * balken;
      var hIst = d.ist / max * (h - 60), hSoll = d.soll / max * (h - 60);
      ctx.fillStyle = "#1F4E78";
      ctx.fillRect(x + balken * 0.15, h - 30 - hIst, balken * 0.3, hIst);
      ctx.fillStyle = "#C00000";
      ctx.fillRect(x + balken * 0.5, h - 30 - hSoll, balken * 0.3, hSoll);
      ctx.fillStyle = "#333"; ctx.font = "20px sans-serif"; ctx.textAlign = "center";
      ctx.fillText(d.name, x + balken / 2, h - 8);
    });
    ctx.textAlign = "left"; ctx.font = "20px sans-serif";
    ctx.fillStyle = "#1F4E78"; ctx.fillRect(20, 16, 18, 18); ctx.fillStyle = "#333"; ctx.fillText("Ist", 46, 31);
    ctx.fillStyle = "#C00000"; ctx.fillRect(90, 16, 18, 18); ctx.fillStyle = "#333"; ctx.fillText("Soll", 116, 31);
  }

  function renderAll() {
    renderKarten();
    renderSaldo();
    renderTabelle();
    renderChart();
  }

  // ---------- Excel-Export ----------
  function exportExcel() {
    var y = jahr(), fts = feiertage(y);
    var rows = [["Datum", "Wochentag", "Beginn", "Ende", "Mittagspause (Min)", "Arbeitszeit (h)", "Status", "Feiertag?", "Werktag?", "Bemerkung"]];
    var letzter = new Date(y, 11, 31);
    for (var d = new Date(y, 0, 1); d <= letzter; d.setDate(d.getDate() + 1)) {
      var key = iso(d), e = eintraege[key] || {};
      var ft = istFeiertag(d, fts), wd = istWerktag(d);
      var status = ft ? "F" : (e.status || "");
      var az = arbeitszeit(e);
      rows.push([iso(d), wochentag(d), e.start || "", e.end || "", e.pause || "", az === "" ? "" : az, status, ft ? "Ja" : "Nein", wd ? "Ja" : "Nein", e.bemerkung || ""]);
    }
    var auswertung = [["Monat", "Ist-Stunden", "Soll-Stunden", "Differenz", "Saldo kumuliert", "+ Stunden", "− Stunden", "Gearbeitete Tage", "Urlaub", "Resturlaub", "Krank", "Feiertage"]];
    var kumUrlaub = 0, kumSaldo = 0;
    for (var m = 0; m < 12; m++) {
      var s = monatsStats(y, m, fts);
      kumUrlaub += s.urlaub;
      kumSaldo += s.differenz;
      auswertung.push([monateNamen[m], s.ist, s.soll, s.differenz, Math.round(kumSaldo * 100) / 100, s.ueber, s.unter, s.gearbeitet, s.urlaub, URLAUB - kumUrlaub, s.krank, s.feiertage]);
    }
    if (typeof XLSX !== "undefined") {
      var wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(rows), "Zeiterfassung");
      XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(auswertung), "Auswertung");
      XLSX.writeFile(wb, "Zeiterfassung_" + y + "_Export.xlsx");
    } else {
      var csv = "﻿" + rows.map(function (r) { return r.join(";"); }).join("\n");
      var blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "Zeiterfassung_" + y + "_Export.csv";
      a.click();
      alert("SheetJS nicht geladen (offline?) – CSV-Export statt .xlsx.");
    }
  }

  // ---------- Init ----------
  document.getElementById("saveBtn").addEventListener("click", async function () {
    var ok = await dateiWaehlenSpeichern();
    if (!ok) {
      var blob = new Blob([packDaten()], { type: "application/json" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = datenDatei();
      a.click();
      alert("Bitte " + datenDatei() + " in den Ordner des Dashboards verschieben.");
    } else {
      alert("Gespeichert in " + datenDatei() + ".");
    }
  });
  document.getElementById("loadBtn").addEventListener("click", async function () {
    if (typeof showOpenFilePicker === "function") {
      try {
        var hs = await showOpenFilePicker({ types: [{ description: "JSON", accept: { "application/json": [".json"] } }], multiple: false });
        var f = await hs[0].getFile();
        await idbSetHandle(hs[0]);
        setDaten(JSON.parse(await f.text()));
        fuelleMonate(); renderAll();
        return;
      } catch (e) { return; }
    }
    document.getElementById("loadFile").click();
  });
  document.getElementById("loadFile").addEventListener("change", function (ev) {
    var f = ev.target.files[0];
    if (!f) return;
    var r = new FileReader();
    r.onload = function () {
      try { setDaten(JSON.parse(r.result)); fuelleMonate(); renderAll(); }
      catch (e) { alert("Ungültige Datei."); }
    };
    r.readAsText(f);
  });

  var userSelect = document.getElementById("userSelect");
  USERS.forEach(function (u) {
    var o = document.createElement("option");
    o.value = u.id; o.textContent = u.name;
    userSelect.appendChild(o);
  });
  userSelect.addEventListener("change", function () {
    ladeAusDatei().then(function (data) {
      if (data) setDaten(data); else { eintraege = {}; anweisung = ""; ladeLokal(); }
      renderAll(); checkAnweisung();
    });
  });
  document.getElementById("anweisungOk").addEventListener("click", function () {
    anweisungGelesen = anweisung;
    speichereEintraege();
    checkAnweisung();
  });

  jahrInput.addEventListener("change", function () { ladeLokal(); renderAll(); });
  monatSelect.addEventListener("change", renderAll);
  document.getElementById("exportBtn").addEventListener("click", exportExcel);

  fuelleMonate();
  ladeAusDatei().then(function (data) {
    if (data) setDaten(data); else ladeLokal();
    renderAll();
    checkAnweisung();
  });
})();
