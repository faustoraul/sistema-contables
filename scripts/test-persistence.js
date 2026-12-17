// Verifica que el documento de commit persiste entre reinicios.
const dbConn = db.getSiblingDB("sistema_contable_db");
const total = dbConn.pruebas.countDocuments({});
const commitDoc = dbConn.pruebas.findOne({ _id: "commit-test" });
print("Documentos en 'pruebas' tras reinicio: " + total);
print("Documento de commit presente: " + (commitDoc !== null));
if (total === 1 && commitDoc !== null) {
  print("RESULTADO: OK — los datos persisten en el volumen.");
} else {
  print("RESULTADO: FALLO — los datos no persistieron.");
}