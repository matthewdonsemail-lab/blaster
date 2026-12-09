import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";

const env = { ...process.env };
for (const line of readFileSync(".env.local", "utf8").split(/\r?\n/)) {
  const m = /^([A-Z][A-Z0-9_]*)=(.*)$/.exec(line);
  if (m) env[m[1]] = m[2];
}

const args = process.argv.slice(2).map((a) => {
  if (a.startsWith("@file:")) return readFileSync(a.slice(6), "utf8");
  return a;
});
const r = spawnSync(process.execPath, ["./packages/blaster-cli/bin/blaster.mjs", ...args], {
  env,
  stdio: "inherit",
});
process.exit(r.status ?? 1);