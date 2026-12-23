// KH: the type check of every push (kh-ci.yml). Our own files must be free of errors. Mealie's come with errors of
// their own: type-errors.json counts them per file, and a file with another number fails. After an upstream merge or a
// repair in Mealie's files: pnpm typecheck --update
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const KNOWN = new URL("type-errors.json", import.meta.url);

/** The lines with an error in OUTPUT of vue-tsc by file; "" holds those that name no file. */
export function errorsByFile(output) {
  const files = {};
  for (const line of output.split("\n").filter(text => /(^|: )error TS\d+: /.test(text))) {
    (files[line.match(/^(.+?)\(\d+,\d+\): /)?.[1] ?? ""] ??= []).push(line);
  }
  return files;
}

/** The number of errors per file of Mealie's; ours are never let through. */
export const countKnown = errors => Object.fromEntries(Object.entries(errors)
  .filter(([file]) => file && !file.startsWith("kh/")).map(([file, lines]) => [file, lines.length]).sort());

/** What fails the check: a report for every file whose number of errors is not the KNOWN one. */
export function reports(errors, known) {
  return [...new Set([...Object.keys(errors), ...Object.keys(known)])].filter(file => (errors[file]?.length ?? 0) !== (known[file] ?? 0))
    .map(file => [`${file || "(no file)"}: ${errors[file]?.length ?? 0} errors, ${known[file] ?? 0} known`, ...(errors[file] ?? [])].join("\n  "));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { status, stdout, stderr } = spawnSync("vue-tsc", ["--noEmit", "--pretty", "false"], {
    encoding: "utf8", maxBuffer: 2 ** 27,
    env: { ...process.env, NODE_OPTIONS: "--max-old-space-size=4096" }, // the 2 GB Node takes in a small container are too few
  });
  if (![0, 1, 2].includes(status)) { // 1 and 2 mean "errors found", everything else that it broke off
    console.error(`vue-tsc broke off (${status})\n${stdout}${stderr}`);
    process.exit(1);
  }
  const errors = errorsByFile(stdout);
  if (process.argv.includes("--update")) writeFileSync(KNOWN, `${JSON.stringify(countKnown(errors), null, 2)}\n`);
  const failed = reports(errors, JSON.parse(readFileSync(KNOWN, "utf8")));
  console.log(failed.length ? failed.join("\n") : "No new type errors.");
  process.exit(failed.length ? 1 : 0);
}
