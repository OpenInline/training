"use strict";

// Replay the original deltas. Never send requests to a completion server.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const editor = path.resolve(process.argv[2]);
const pins = require("./extension.json");
const hash = data => createHash("sha256").update(data).digest("hex");

// The five shared processors are byte-identical to the earlier public suite.
// The 0.7.0 language registry adds the optional language rules.
for (const name of ["adjacent", "completion", "fim", "markdown", "output", "languages"]) {
  const file = name + ".js";
  const expected = name === "languages"
    ? "2b15bd21fcee7cd2b1671eb13752c15e10bca13709e1823803bcd986420e8a5e"
    : pins.files["out/" + file];
  assert.equal(hash(fs.readFileSync(path.join(editor, file))), expected, file);
}

const { windowFor, promptFor } = require(path.join(editor, "fim.js"));
const { completionStream } = require(path.join(editor, "completion.js"));
const { supportedRules } = require(path.join(editor, "languages.js"));
const settings = { additionalLanguages: true, genericLanguages: ["rust"] };

function processRow({ language, left, right, chunks }) {
  const gap = windowFor({ left, right }, "responsive");
  const rules = supportedRules(language, settings);
  assert.ok(rules);
  const prompt = promptFor(gap, "qwen", [], "editor.txt");
  if (!chunks) return prompt;
  const append = completionStream(gap, "auto", rules);
  let text = "";
  for (const delta of chunks) {
    const result = append(delta);
    text = result.text;
    if (result.stop) break;
  }
  return { key: hash(prompt), visible: text.trim() ? text : "" };
}

const rows = JSON.parse(fs.readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(rows.map(processRow)));
