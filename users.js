/* Gemeinsame Konfiguration: Profile (3 Gründer + 1 Angestellter) */
var USERS = [
  { id: "milan-zivadinovic", name: "Milan Zivadinovic" },
  { id: "sanja-krznaric", name: "Sanja Krznaric" },
  { id: "christian-rehrl", name: "Christian Rehrl" },
  { id: "ma-001", name: "Angestellter (PN 001)" }
];
function userName(id) {
  var u = USERS.find(function (x) { return x.id === id; });
  return u ? u.name : id;
}
