// Inicializa el replica set si aún no está configurado.
// Es idempotente: puede ejecutarse múltiples veces sin efectos secundarios.
try {
  const status = rs.status();
  if (status.ok === 1) {
    print("Replica set ya inicializada. No se requieren cambios.");
  }
} catch (err) {
  print("Inicializando replica set rs0...");
  rs.initiate({
    _id: "rs0",
    members: [{ _id: 0, host: "mongo:27017" }],
  });
  print("Replica set inicializada correctamente.");
}