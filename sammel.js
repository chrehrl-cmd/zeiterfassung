/* Sammeldashboard: fasst die Datendateien aller Profile zusammen + Anweisungen */
(function () {
  "use strict";
  var TAGESATZ = 8, URLAUB = 30;
  var daten = {}; // userId -> {jahr, eintraege, anweisung, anweisungGelesen}

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function iso(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function ostern(jahr) {
    var a = jahr % 19, b = Math.floor(jahr / 100), c = jahr % 100;
    var d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25);
    var g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30;
    var i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7;
    var m = Math.floor((a + 11 * h + 22 * l) / 451);
    return new Date(jahr, Math.floor((h + l - 7 * m + 114) / 31) - 1, ((h + l - 7 * m + 114) % 31) + 1);
  }
  function feiertage(jahr) {
    var o = ostern(jahr);
    function add(t) { var d = new Date(o); d.setDate(d.getDate() + t); return d; }
    return [new Date(jahr,0,1), new Date(jahr,0,6), add(1), new Date(jahr,4,1), add(39), add(50), add(60),
            new Date(jahr,7,15), new Date(jahr,9,26), new Date(jahr,10,1), new Date(jahr,11,8), new Date(jahr,11,25), new Date(jahr,11,26)];
  }
  function istFeiertag(d, fts) { var s = iso(d); return fts.some(function (f) { return iso(f) === s; }); }
  function istWerktag(d) { var w = d.getDay(); return w >= 1 && w <= 5; }
  function arbeitszeit(e) {
    if (!e || !e.start || !e.end) return "";
    var s = e.start.split(":"), en = e.end.split(":");
    var min = (+en[0]) * 60 + (+en[1]) - ((+s[0]) * 60 + (+s[1]));
    if (min < 0) min += 1440;
    return Math.round((min - (parseFloat(e.pause) || 0)) / 60 * 100) / 100;
  }
  function monatsStats(jahr, monat, fts, eintraege) {
    var tage = new Date(jahr, monat + 1, 0).getDate();
    var ist = 0, gearbeitet = 0, urlaub = 0, krank = 0, feiertage = 0, ueber = 0, unter = 0, werktageSoll = 0;
    for (var t = 1; t <= tage; t++) {
      var d = new Date(jahr, monat, t), e = eintraege[iso(d)] || {};
      var ft = istFeiertag(d, fts), wd = istWerktag(d);
      var status = ft ? (e.status || "F") : (e.status || "");
      var az = arbeitszeit(e), worked = az !== "";
      if (wd && (!ft || worked)) werktageSoll++;
      if (status === "U" && wd && !ft) { urlaub++; werktageSoll--; }
      if (status === "K" && wd && !ft) { krank++; werktageSoll--; }
      if (ft && !worked) feiertage++;
      if (worked) { ist += az; gearbeitet++; if (az > 8) ueber += az - 8; else unter += az - 8; }
    }
    var soll = werktageSoll * TAGESATZ;
    return { ist: r2(ist), soll: soll, differenz: r2(ist - soll), gearbeitet: gearbeitet, urlaub: urlaub, krank: krank,
             feiertage: feiertage, ueber: r2(ueber), unter: r2(unter) };
  }
  function r2(x) { return Math.round(x * 100) / 100; }
  function jahrStats(jahr, fts, eintraege) {
    var g = { ist: 0, soll: 0, urlaub: 0, krank: 0, feiertage: 0, ueber: 0, unter: 0, differenz: 0 };
    var kum = 0;
    for (var m = 0; m < 12; m++) {
      var s = monatsStats(jahr, m, fts, eintraege);
      g.ist += s.ist; g.soll += s.soll; g.urlaub += s.urlaub; g.krank += s.krank;
      g.feiertage += s.feiertage; g.ueber += s.ueber; g.unter += s.unter; kum += s.differenz;
    }
    g.ist = r2(g.ist); g.differenz = r2(kum); g.saldo = r2(g.ueber + g.unter);
    g.resturlaub = URLAUB - g.urlaub;
    return g;
  }

  var jahrInput = document.getElementById("jahr");
  var monatSelect = document.getElementById("monat");
  var monateNamen = ["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"];
  monateNamen.forEach(function (n, i) {
    var o = document.createElement("option"); o.value = i; o.textContent = n; monatSelect.appendChild(o);
  });

  function jahr() { return parseInt(jahrInput.value, 10) || 2027; }

  document.getElementById("loadBtn").addEventListener("click", function () {
    document.getElementById("loadFiles").click();
  });
  document.getElementById("loadFiles").addEventListener("change", function (ev) {
    var files = Array.from(ev.target.files);
    var pending = files.length;
    files.forEach(function (f) {
      var r = new FileReader();
      r.onload = function () {
        try {
          var d = JSON.parse(r.result);
          if (d && d.user) daten[d.user] = d;
        } catch (e) { }
        if (--pending === 0) renderAll();
      };
      r.readAsText(f);
    });
  });

  function renderTabelle() {
    var y = jahr(), m = parseInt(monatSelect.value, 10), fts = feiertage(y);
    var tb = document.querySelector("#tabelle tbody");
    tb.innerHTML = "";
    var tot = { ist: 0, soll: 0, differenz: 0, ueber: 0, unter: 0, resturlaub: 0, feiertage: 0, krank: 0 };
    var kumSaldo = 0;
    USERS.forEach(function (u) {
      var d = daten[u.id];
      var s = d ? monatsStats(d.jahr || y, m, fts, d.eintraege || {}) : { ist: 0, soll: 0, differenz: 0, ueber: 0, unter: 0, urlaub: 0, krank: 0, feiertage: 0 };
      var j = d ? jahrStats(d.jahr || y, fts, d.eintraege || {}) : { resturlaub: URLAUB };
      kumSaldo += s.differenz;
      var tr = document.createElement("tr");
      tr.innerHTML = "<td>" + u.name + (d ? "" : " (keine Daten)") + "</td><td>" + s.ist.toFixed(1) + "</td><td>" + s.soll.toFixed(1) +
        "</td><td>" + s.differenz.toFixed(1) + "</td><td>" + kumSaldo.toFixed(1) + "</td><td>" + s.ueber.toFixed(1) +
        "</td><td>" + s.unter.toFixed(1) + "</td><td>" + j.resturlaub + "</td><td>" + s.feiertage + "</td><td>" + s.krank + "</td>";
      tb.appendChild(tr);
      tot.ist += s.ist; tot.soll += s.soll; tot.differenz += s.differenz; tot.ueber += s.ueber; tot.unter += s.unter;
      tot.resturlaub += j.resturlaub; tot.feiertage += s.feiertage; tot.krank += s.krank;
    });
    var g = document.createElement("tr");
    g.className = "gesamt";
    g.innerHTML = "<td>Gesamt</td><td>" + tot.ist.toFixed(1) + "</td><td>" + tot.soll.toFixed(1) + "</td><td>" + tot.differenz.toFixed(1) +
      "</td><td>" + tot.differenz.toFixed(1) + "</td><td>" + tot.ueber.toFixed(1) + "</td><td>" + tot.unter.toFixed(1) +
      "</td><td>" + tot.resturlaub + "</td><td>" + tot.feiertage + "</td><td>" + tot.krank + "</td>";
    tb.appendChild(g);
  }

  function renderKarten() {
    var y = jahr(), fts = feiertage(y);
    var k = document.getElementById("karten");
    k.innerHTML = "";
    var tot = { ist: 0, soll: 0, differenz: 0, ueber: 0, unter: 0, resturlaub: 0 };
    USERS.forEach(function (u) {
      var d = daten[u.id];
      if (!d) return;
      var g = jahrStats(d.jahr || y, fts, d.eintraege || {});
      tot.ist += g.ist; tot.soll += g.soll; tot.differenz += g.differenz; tot.ueber += g.ueber; tot.unter += g.unter; tot.resturlaub += g.resturlaub;
    });
    [["Ist-Stunden (alle)", tot.ist.toFixed(1) + " h"], ["Soll-Stunden (alle)", tot.soll.toFixed(1) + " h"],
     ["Saldo gesamt", tot.differenz.toFixed(1) + " h"], ["+ Stunden", "+" + tot.ueber.toFixed(1) + " h"],
     ["− Stunden", tot.unter.toFixed(1) + " h"], ["Resturlaub gesamt", tot.resturlaub + " Tage"]
    ].forEach(function (p) {
      var d = document.createElement("div");
      d.className = "karte";
      d.innerHTML = '<div class="wert">' + p[1] + '</div><div class="titel">' + p[0] + "</div>";
      k.appendChild(d);
    });
  }

  function renderChart() {
    var y = jahr(), m = parseInt(monatSelect.value, 10), fts = feiertage(y);
    var cv = document.getElementById("chart"), ctx = cv.getContext("2d");
    var w = cv.width = cv.offsetWidth * 2, h = cv.height = 220 * 2;
    ctx.clearRect(0, 0, w, h);
    var rows = USERS.map(function (u) {
      var d = daten[u.id];
      var s = d ? monatsStats(d.jahr || y, m, fts, d.eintraege || {}) : { ist: 0, soll: 0 };
      return { name: u.name, ist: s.ist, soll: s.soll };
    });
    var max = Math.max(1, ...rows.map(function (r) { return Math.max(r.ist, r.soll); }));
    var bw = w / rows.length;
    rows.forEach(function (r, i) {
      var x = i * bw;
      ctx.fillStyle = "#1F4E78";
      ctx.fillRect(x + bw * 0.15, h - 30 - r.ist / max * (h - 60), bw * 0.3, r.ist / max * (h - 60));
      ctx.fillStyle = "#C00000";
      ctx.fillRect(x + bw * 0.5, h - 30 - r.soll / max * (h - 60), bw * 0.3, r.soll / max * (h - 60));
      ctx.fillStyle = "#333"; ctx.font = "18px sans-serif"; ctx.textAlign = "center";
      ctx.fillText(r.name, x + bw / 2, h - 8);
    });
    ctx.textAlign = "left"; ctx.font = "18px sans-serif";
    ctx.fillStyle = "#1F4E78"; ctx.fillRect(20, 14, 16, 16); ctx.fillStyle = "#333"; ctx.fillText("Ist", 42, 28);
    ctx.fillStyle = "#C00000"; ctx.fillRect(80, 14, 16, 16); ctx.fillStyle = "#333"; ctx.fillText("Soll", 102, 28);
  }

  function renderAnweisungen() {
    var box = document.getElementById("anweisungen");
    box.innerHTML = "";
    USERS.forEach(function (u) {
      var d = daten[u.id] || { user: u.id, jahr: jahr(), eintraege: {}, anweisung: "" };
      daten[u.id] = d;
      var div = document.createElement("div");
      div.className = "userblock";
      div.innerHTML = "<h3>" + u.name + "</h3>" +
        '<textarea id="anw-' + u.id + '" placeholder="Anweisung für ' + u.name + '...">' + (d.anweisung || "") + "</textarea>" +
        '<button class="klein" data-user="' + u.id + '" style="margin-top:6px">💾 Anweisung speichern</button>';
      box.appendChild(div);
    });
    box.querySelectorAll("button[data-user]").forEach(function (b) {
      b.addEventListener("click", function () {
        var id = b.dataset.user;
        daten[id].anweisung = document.getElementById("anw-" + id).value;
        daten[id].anweisungGelesen = ""; // Popup erneut anzeigen
        daten[id].jahr = daten[id].jahr || jahr();
        var json = JSON.stringify(daten[id], null, 1);
        var a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([json], { type: "application/json" }));
        a.download = "dashboard-daten-" + id + ".json";
        a.click();
        alert("Anweisung für " + userName(id) + " gespeichert – Datei dashboard-daten-" + id + ".json im Dashboard-Ordner ersetzen. Sie poppt beim nächsten Öffnen des persönlichen Dashboards auf.");
      });
    });
  }

  function renderAll() { renderTabelle(); renderKarten(); renderChart(); renderAnweisungen(); }
  jahrInput.addEventListener("change", renderAll);
  monatSelect.addEventListener("change", renderAll);
  renderAll();
})();
