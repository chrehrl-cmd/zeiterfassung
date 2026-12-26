/* Gemeinsame Konfiguration: Profile (3 Gründer + 1 Mitarbeiter) */
var USERS = [
  { id: "gruender1", name: "Gründer 1" },
  { id: "gruender2", name: "Gründer 2" },
  { id: "gruender3", name: "Gründer 3" },
  { id: "mitarbeiter1", name: "Mitarbeiter 1" }
];
function userName(id) {
  var u = USERS.find(function (x) { return x.id === id; });
  return u ? u.name : id;
}
