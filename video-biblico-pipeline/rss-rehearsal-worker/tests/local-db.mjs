// Real SQLite SQL, a local test-only approximation of the D1 binding contract.
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";

export function localDb(schema = new URL("../schema.sql", import.meta.url)) {
  const sql = new DatabaseSync(":memory:", { enableForeignKeyConstraints: true });
  sql.exec(readFileSync(schema, "utf8"));
  const db = {
    prepare(statement) {
      return { async first() { return sql.prepare(statement).get(); }, bind(...params) {
        return { async first() { return sql.prepare(statement).get(...params); }, async run() {
          const result = sql.prepare(statement).run(...params.map(p =>
            p instanceof ArrayBuffer ? new Uint8Array(p) : p));
          return { success: true, meta: { changes: Number(result.changes) } };
        }};
      }};
    },
    async batch(statements) {
      sql.exec("BEGIN");
      try {
        const results = [];
        for (const statement of statements) results.push(await statement.run());
        sql.exec("COMMIT");
        return results;
      } catch (error) {
        sql.exec("ROLLBACK");
        throw error;
      }
    },
  };
  return { sql, db };
}

export function readback(sql) {
  return sql.prepare("SELECT country, collected_at_utc, request_sha256, payload_sha256, bytes, hex(payload) AS payload_hex FROM synthetic_schedule_captures ORDER BY country").all();
}
