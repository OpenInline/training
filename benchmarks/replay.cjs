// Serial FIM replay using the pinned OpenInline processor. No generation on --check.
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const [ext, suite, mode, url, model] = process.argv.slice(2);
const digest = (s) => createHash("sha256").update(s).digest("hex");
const pins = require("./extension.json");
for (const [file, hash] of Object.entries(pins.files)) {
  assert.equal(digest(fs.readFileSync(path.join(ext, file))), hash, file);
}
const { endpoint, warmUp, complete } = require(path.join(ext, "out/transport"));
const { generate } = require(path.join(ext, "out/generation"));
const { windowFor, promptFor } = require(path.join(ext, "out/fim"));
const { completionStream } = require(path.join(ext, "out/completion"));
const cases = JSON.parse(fs.readFileSync(0, "utf8"));
const go = suite.startsWith("go-");
async function main() {
  const rows = cases.map((c) => {
    const gap = windowFor(c, "responsive");
    const prompt = promptFor(gap, "qwen", [], go ? c.file : "draft.md");
    const ph = digest(prompt);
    assert.equal(c.prompt_hash, ph, String(c.id));
    return { id: c.id, gap, prompt, ph };
  });
  assert.equal(new Set(rows.map((r) => r.ph)).size, rows.length);
  if (mode === "check") return;
  assert.equal(mode, "capture");
  const address = new URL(url);
  assert.ok(["127.0.0.1", "localhost", "[::1]"].includes(address.hostname));
  const server = { base: endpoint(url), key: process.env.OPENINLINE_BENCH_KEY };
  await warmUp(server, model, AbortSignal.timeout(60000));
  const options = {
    model,
    temperature: 0,
    maxTokens: go ? 128 : 24,
    multiline: "auto",
  };
  for (const pass of suite === "markdown" ? [1, 2, 3, 0] : [1]) {
    const order = rows.slice();
    if (suite === "markdown")
      order.sort((a, b) =>
        digest(pass + "-" + a.id).localeCompare(digest(pass + "-" + b.id)),
      );
    for (const { id, gap, prompt, ph } of order) {
      const signal = AbortSignal.timeout(go ? 3000 : pass ? 1500 : 5000);
      let text = "",
        raw = "";
      const start = performance.now();
      if (go) {
        text = await generate(
          server,
          options,
          prompt,
          signal,
          gap,
          "go",
          () => {},
          () => {},
        );
      } else {
        const append = completionStream(gap, "auto", "markdown");
        let stopped = false;
        for await (const part of complete(
          server,
          model,
          prompt,
          signal,
          options,
        )) {
          if (!part) continue;
          raw += part;
          if (stopped) continue;
          const value = append(part);
          text = value.text;
          stopped = value.stop;
          if (pass && stopped) break;
        }
      }
      const ms = performance.now() - start;
      process.stdout.write(
        JSON.stringify({ id, ph, pass, text, raw, ms }) + "\n",
      );
    }
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
