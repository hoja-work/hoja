// HOJA-1038: a description that opens with an artifact link line is split at that line.
import assert from "node:assert/strict";
import { splitArtifactLine } from "../src/artifactRef.ts";
import { briefFromText } from "../src/graph/task-detail/briefFromText.ts";

const line = "[Plan](/workspace/artifacts/a1b2-c3)";
assert.deepEqual(splitArtifactLine(line), { line, rest: "" });
assert.deepEqual(
  splitArtifactLine(
    `\n  ${line}  \r\n\r\nPay in three steps.\n\n- [ ] One step\n`,
  ),
  { line, rest: "Pay in three steps.\n\n- [ ] One step" },
);
assert.equal(
  splitArtifactLine("[Plan](/workspace/artifacts/a1?v=2)\nText.").rest,
  "Text.",
);
// Only the opening line counts, and only a line that is nothing but the link.
for (const text of [
  "",
  null,
  undefined,
  `Text.\n\n${line}`,
  `See ${line} for the plan.`,
  "[Task](/workspace/task/ENG-1)",
  "[Plan](https://x.test/workspace/artifacts/a1)",
  "[Plan](/workspace/artifacts/a1/extra)",
  "[Plan](/workspace/artifacts/a1?v=x)",
  "[Plan](/workspace/artifacts/a1?v=1&next=/)",
])
  assert.equal(splitArtifactLine(text), null, String(text));

// The link line is not the brief's goal: the brief is built from what follows it.
const lead = splitArtifactLine(
  `${line}\n\nPay in three steps.\n\n## Acceptance\n- [ ] One step`,
);
const brief = briefFromText("T", lead.rest);
assert.equal(brief.goal, "Pay in three steps.");
assert.deepEqual(
  brief.blocks.map((block) => block.type),
  ["checklist"],
);
assert.equal(briefFromText("T", splitArtifactLine(line).rest), null);
console.log("artifact references: ok");
