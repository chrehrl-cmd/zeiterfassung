/* Zeiterfassung Dashboard – Logik (Jahr frei wählbar, österr. Feiertage, Wochen-Eintrag, Excel-Export) */
(function () {
  "use strict";

  var TAGESATZ = 8;          // Soll-Wochenstunden 40 / 5
  var URLAUB = 30;           // Urlaubstage/Jahr
  var eintraege = {};        // "YYYY-MM-DD" -> {start, end, pause, status, bemerkung}
  var wochen = {};           // "YYYY-KWww" -> {1:{start,end,pause}, ... 5:...} (1=Mo .. 5=Fr)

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

  // ISO-Kalenderwoche einer Datum
  function kwOf(d) {
    var date = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
    var dayNum = date.getUTCDay() || 7;
    date.setUTCDate(date.getUTCDate() + 4 - dayNum);
    var yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1));
    return Math.ceil((((date - yearStart) / 86400000) + 1) / 7);
  }
  // Montag der ISO-Kalenderwoche kw im Jahr
  function montagOfKW(jahr, kw) {
    var jan4 = new Date(jahr, 0, 4);
    var d = new Date(jan4);
    d.setDate(d.getDate() - (jan4.getDay() || 7) + 1 + (kw - 1) * 7);
    return d;
  }
  function kwKey(jahr, kw) { return jahr + "-KW" + pad(kw); }

  function arbeitszeit(e) {
    if (!e || !e.start || !e.end) return "";
    var s = e.start.split(":"), en = e.end.split(":");
    var minuten = (+en[0]) * 60 + (+en[1]) - ((+s[0]) * 60 + (+s[1]));
    if (minuten < 0) minuten += 24 * 60; // Nacht-Schicht
    return Math.round((minuten - (parseFloat(e.pause) || 0)) / 60 * 100) / 100;
  }

  function monatsStats(jahr, monat, fts) {
    var tage = new Date(jahr, monat + 1, 0).getDate();
    var ist = 0, gearbeitet = 0, urlaub = 0, krank = 0, feiertage = 0, ueber = 0, werktageSoll = 0;
    for (var t = 1; t <= tage; t++) {
      var d = new Date(jahr, monat, t);
      var key = iso(d), e = eintraege[key] || {};
      var ft = istFeiertag(d, fts), wd = istWerktag(d);
      var status = ft ? "F" : (e.status || "");
      if (wd && !ft) werktageSoll++;
      if (status === "U" && wd && !ft) { urlaub++; werktageSoll--; }
      if (status === "K" && wd && !ft) { krank++; werktageSoll--; }
      if (status === "F") feiertage++;
      var az = arbeitszeit(e);
      if (az !== "") { ist += az; if (az > 8) ueber += az - 8; gearbeitet++; }
    }
    var soll = werktageSoll * TAGESATZ;
    return { ist: Math.round(ist * 100) / 100, soll: soll, differenz: Math.round((ist - soll) * 100) / 100,
             gearbeitet: gearbeitet, urlaub: urlaub, krank: krank, feiertage: feiertage, ueber: Math.round(ueber * 100) / 100 };
  }

  function gesamtStats(jahr, fts) {
    var g = { ist: 0, soll: 0, urlaub: 0, krank: 0, feiertage: 0, ueber: 0 };
    for (var m = 0; m < 12; m++) {
      var s = monatsStats(jahr, m, fts);
      g.ist += s.ist; g.soll += s.soll; g.urlaub += s.urlaub; g.krank += s.krank;
      g.feiertage += s.feiertage; g.ueber += s.ueber;
    }
    g.ist = Math.round(g.ist * 100) / 100; g.differenz = Math.round((g.ist - g.soll) * 100) / 100;
    g.resturlaub = URLAUB - g.urlaub;
    return g;
  }

  // ---------- Persistenz: dashboard-daten.json im Dashboard-Ordner ----------
  var DATEN_DATEI = "dashboard-daten.json";
  function jahr() { return parseInt(document.getElementById("jahr").value, 10) || 2027; }
  function storageKey() { return "zeiterfassung_daten_" + jahr(); }
  function packDaten() { return JSON.stringify({ jahr: jahr(), eintraege: eintraege, wochen: wochen }, null, 1); }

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
        suggestedName: DATEN_DATEI,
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
        if (raw) { var d = JSON.parse(raw); eintraege = d.eintraege || {}; wochen = d.wochen || {}; }
      }
    } catch (e) { }
  }
  function speichereEintraege() {
    try { if (typeof localStorage !== "undefined") localStorage.setItem(storageKey(), packDaten()); } catch (e) { }
    schreibeInDatei();
  }
  function setDaten(data) {
    eintraege = data.eintraege || {};
    wochen = data.wochen || {};
    if (data.jahr) document.getElementById("jahr").value = data.jahr;
    try { if (typeof localStorage !== "undefined") localStorage.setItem(storageKey(), packDaten()); } catch (e) { }
  }

  // ---------- DOM ----------
  var jahrInput = document.getElementById("jahr");
  var monatSelect = document.getElementById("monat");
  var kwSelect = document.getElementById("kwSelect");
  var monateNamen = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
  var kwTage = ["Mo", "Di", "Mi", "Do", "Fr"];

  function fuelleMonate() {
    monatSelect.innerHTML = "";
    monateNamen.forEach(function (n, i) {
      var o = document.createElement("option"); o.value = i; o.textContent = n; monatSelect.appendChild(o);
    });
  }
  function fuelleKW() {
    kwSelect.innerHTML = "";
    var y = jahr();
    var letzte = kwOf(new Date(y, 11, 28)); // 28.12. liegt immer in der letzten KW
    for (var k = 1; k <= letzte; k++) {
      var o = document.createElement("option");
      var mo = montagOfKW(y, k);
      o.value = k;
      o.textContent = "KW " + pad(k) + " (" + pad(mo.getDate()) + "." + pad(mo.getMonth() + 1) + ".)";
      kwSelect.appendChild(o);
    }
    // aktuelle KW vorauswählen
    kwSelect.value = kwOf(new Date());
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
      ["Ist-Stunden (Jahr)", g.ist.toFixed(1) + " h"],
      ["Resturlaub", g.resturlaub + " Tage"],
      ["Überstunden (Jahr)", g.ueber.toFixed(1) + " h"]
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
    var status = ft ? "F" : (e.status || "");
    var az = arbeitszeit(e);
    var tr = document.createElement("tr");
    if (ft) tr.className = "feiertag"; else if (!wd) tr.className = "wochenende";
    tr.innerHTML =
      "<td>" + pad(d.getDate()) + "." + pad(d.getMonth() + 1) + ".</td>" +
      "<td>" + wochentag(d) + "</td>" +
      '<td><input data-f="start" value="' + (e.start || "") + '" placeholder="HH:MM"></td>' +
      '<td><input data-f="end" value="' + (e.end || "") + '" placeholder="HH:MM"></td>' +
      '<td><input data-f="pause" type="number" min="0" max="720" value="' + (e.pause || "") + '"></td>' +
      "<td>" + (az === "" ? "" : az.toFixed(2)) + "</td>" +
      '<td><select data-f="status"' + (ft ? " disabled" : "") + ">" +
      '<option value=""' + (status === "" ? " selected" : "") + ">–</option>" +
      '<option value="U"' + (status === "U" ? " selected" : "") + ">U</option>" +
      '<option value="K"' + (status === "K" ? " selected" : "") + ">K</option>" +
      '<option value="D"' + (status === "D" ? " selected" : "") + ">D</option>" +
      '<option value="S"' + (status === "S" ? " selected" : "") + ">S</option>" +
      "</select></td>" +
      "<td>" + (ft ? "Ja" : "") + "</td>" +
      '<td><button class="klein vortagBtn" title="Vortag übernehmen">⎘</button></td>' +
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

  function uebernimmVortag(key) {
    var d = parseISO(key);
    d.setDate(d.getDate() - 1);
    var prev = eintraege[iso(d)];
    if (prev) {
      eintraege[key] = { start: prev.start, end: prev.end, pause: prev.pause, bemerkung: prev.bemerkung };
      speichereEintraege();
      renderAll();
    }
  }

  // ---------- Wochen-Eintrag ----------
  function renderWochenPanel() {
    var y = jahr(), kw = parseInt(kwSelect.value, 10) || 1;
    var key = kwKey(y, kw);
    var data = wochen[key] || {};
    var body = document.getElementById("kwBody");
    body.innerHTML = "";
    var mo = montagOfKW(y, kw);
    for (var i = 1; i <= 5; i++) {
      var d = new Date(mo); d.setDate(d.getDate() + i - 1);
      var e = data[i] || {};
      var tr = document.createElement("tr");
      tr.innerHTML =
        "<td>" + kwTage[i - 1] + " " + pad(d.getDate()) + "." + pad(d.getMonth() + 1) + ".</td>" +
        '<td><input data-i="' + i + '" data-f="start" value="' + (e.start || "") + '" placeholder="HH:MM"></td>' +
        '<td><input data-i="' + i + '" data-f="end" value="' + (e.end || "") + '" placeholder="HH:MM"></td>' +
        '<td><input data-i="' + i + '" data-f="pause" type="number" min="0" max="720" value="' + (e.pause || "") + '"></td>';
      (function (i) {
        tr.querySelectorAll("input").forEach(function (inp) {
          if (inp.dataset.f === "start" || inp.dataset.f === "end") {
            inp.addEventListener("input", function () {
              var v = inp.value.replace(/[^0-9]/g, "").slice(0, 4);
              inp.value = v.length > 2 ? v.slice(0, 2) + ":" + v.slice(2) : v;
            });
          }
          inp.addEventListener("change", function () {
            var k = kwKey(jahr(), parseInt(kwSelect.value, 10));
            wochen[k] = wochen[k] || {};
            wochen[k][i] = wochen[k][i] || {};
            wochen[k][i][inp.dataset.f] = inp.value;
            speichereEintraege();
          });
        });
      })(i);
      body.appendChild(tr);
    }
    document.getElementById("kwHinweis").textContent =
      "KW " + pad(kw) + " " + y + ": Mo " + pad(mo.getDate()) + "." + pad(mo.getMonth() + 1) + ". – Fr " +
      (function(){var f=new Date(mo); f.setDate(f.getDate()+4); return pad(f.getDate())+"."+pad(f.getMonth()+1);})() + ". „Woche eintragen“ übernimmt die Zeiten auf Mo–Fr dieser KW.";
  }

  function kwEintragen() {
    var y = jahr(), kw = parseInt(kwSelect.value, 10);
    var data = wochen[kwKey(y, kw)] || {};
    var mo = montagOfKW(y, kw);
    var fts = feiertage(y);
    for (var i = 1; i <= 5; i++) {
      var d = new Date(mo); d.setDate(d.getDate() + i - 1);
      if (istFeiertag(d, fts)) continue; // Feiertage nicht überschreiben
      var e = data[i];
      if (e && e.start && e.end) {
        eintraege[iso(d)] = { start: e.start, end: e.end, pause: e.pause || "" };
      }
    }
    speichereEintraege();
    renderAll();
  }

  function kwVorwocheUebernehmen() {
    var y = jahr(), kw = parseInt(kwSelect.value, 10);
    var prev = wochen[kwKey(y, kw - 1)] || (kw === 1 ? wochen[kwKey(y - 1, 53)] : null) || wochen[kwKey(y, kw - 1)];
    if (prev) {
      wochen[kwKey(y, kw)] = JSON.parse(JSON.stringify(prev));
      speichereEintraege();
    }
    renderWochenPanel();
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
    renderTabelle();
    renderWochenPanel();
    renderChart();
  }

  // ---------- Excel-Export ----------
  function exportExcel() {
    var y = jahr(), fts = feiertage(y);
    var rows = [["Datum", "Wochentag", "Beginn", "Ende", "Pause (Min)", "Arbeitszeit (h)", "Status", "Feiertag?", "Werktag?", "Bemerkung"]];
    var letzter = new Date(y, 11, 31);
    for (var d = new Date(y, 0, 1); d <= letzter; d.setDate(d.getDate() + 1)) {
      var key = iso(d), e = eintraege[key] || {};
      var ft = istFeiertag(d, fts), wd = istWerktag(d);
      var status = ft ? "F" : (e.status || "");
      var az = arbeitszeit(e);
      rows.push([iso(d), wochentag(d), e.start || "", e.end || "", e.pause || "", az === "" ? "" : az, status, ft ? "Ja" : "Nein", wd ? "Ja" : "Nein", e.bemerkung || ""]);
    }
    var auswertung = [["Monat", "Ist-Stunden", "Soll-Stunden", "Differenz", "Gearbeitete Tage", "Urlaub", "Resturlaub", "Krank", "Feiertage", "Überstunden"]];
    var kumUrlaub = 0;
    for (var m = 0; m < 12; m++) {
      var s = monatsStats(y, m, fts);
      kumUrlaub += s.urlaub;
      auswertung.push([monateNamen[m], s.ist, s.soll, s.differenz, s.gearbeitet, s.urlaub, URLAUB - kumUrlaub, s.krank, s.feiertage, s.ueber]);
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
      a.download = DATEN_DATEI;
      a.click();
      alert("Bitte " + DATEN_DATEI + " in den Ordner des Dashboards verschieben.");
    } else {
      alert("Gespeichert in " + DATEN_DATEI + ".");
    }
  });
  document.getElementById("loadBtn").addEventListener("click", async function () {
    if (typeof showOpenFilePicker === "function") {
      try {
        var hs = await showOpenFilePicker({ types: [{ description: "JSON", accept: { "application/json": [".json"] } }], multiple: false });
        var f = await hs[0].getFile();
        await idbSetHandle(hs[0]);
        setDaten(JSON.parse(await f.text()));
        fuelleMonate(); fuelleKW(); renderAll();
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
      try { setDaten(JSON.parse(r.result)); fuelleMonate(); fuelleKW(); renderAll(); }
      catch (e) { alert("Ungültige Datei."); }
    };
    r.readAsText(f);
  });
  document.getElementById("kwEintragenBtn").addEventListener("click", kwEintragen);
  document.getElementById("kwVorwocheBtn").addEventListener("click", kwVorwocheUebernehmen);

  jahrInput.addEventListener("change", function () { ladeLokal(); fuelleKW(); renderAll(); });
  monatSelect.addEventListener("change", renderAll);
  kwSelect.addEventListener("change", renderWochenPanel);
  document.getElementById("exportBtn").addEventListener("click", exportExcel);

  fuelleMonate();
  fuelleKW();
  ladeAusDatei().then(function (data) {
    if (data) setDaten(data); else ladeLokal();
    fuelleKW();
    renderAll();
  });
})();
