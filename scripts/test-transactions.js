// Prueba de transacciones commit y rollback en el replica set rs0.
// Se ejecuta con: mongosh --file /scripts/test-transactions.js

const dbName = "sistema_contable_db";
const dbConn = db.getSiblingDB(dbName);

// Limpieza previa por si quedó algo de una ejecución anterior
dbConn.pruebas.deleteMany({});

// ---------- Prueba 1: transacción con confirmación ----------
let commitOk = false;
const s1 = db.getMongo().startSession();
s1.startTransaction();
try {
  const coll1 = s1.getDatabase(dbName).pruebas;
  coll1.insertOne({ _id: "commit-test", valor: 1 });
  s1.commitTransaction();
  commitOk = true;
  print("Transacción de confirmación: OK");
} catch (e) {
  s1.abortTransaction();
  print("Error en transacción de confirmación: " + e.message);
} finally {
  s1.endSession();
}

// ---------- Prueba 2: transacción con rollback ----------
let rollbackOk = false;
const s2 = db.getMongo().startSession();
s2.startTransaction();
try {
  const coll2 = s2.getDatabase(dbName).pruebas;
  coll2.insertOne({ _id: "rollback-test", valor: 2 });
  throw new Error("Fallo simulado para forzar rollback");
} catch (e) {
  s2.abortTransaction();
  rollbackOk = true;
  print("Transacción de rollback: OK (el documento no debe existir)");
} finally {
  s2.endSession();
}

// ---------- Verificación final ----------
const total = dbConn.pruebas.countDocuments({});
const commitDoc = dbConn.pruebas.findOne({ _id: "commit-test" });
const rollbackDoc = dbConn.pruebas.findOne({ _id: "rollback-test" });

print("---");
print("Documentos totales en 'pruebas': " + total);
print("Documento de commit presente: " + (commitDoc !== null));
print("Documento de rollback presente: " + (rollbackDoc !== null));

if (commitOk && rollbackOk && total === 1 && commitDoc !== null && rollbackDoc === null) {
  print("RESULTADO: OK — transacciones verificadas correctamente.");
} else {
  print("RESULTADO: FALLO — revisar los valores anteriores.");
}