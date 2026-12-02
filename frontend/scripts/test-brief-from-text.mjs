// HOJA-1038: a text description is shown as a brief, without changing what is stored.
import assert from "node:assert/strict";
import { briefFromText } from "../src/graph/task-detail/briefFromText.ts";

assert.equal(briefFromText("T", ""), null);
assert.equal(briefFromText("T", "  \n<!-- hoja-task:1 -->\n"), null);

const brief = briefFromText(
  "Shorten checkout",
  `Pay is reachable in **three** steps on a phone.

People leave at the address step.

## Plan
1. Merge address and shipping
2. Fold review into the pay sheet

## Acceptance criteria
- [x] Address and shipping share one step
- [ ] No step scrolls at 390px
  on any phone

## Notes
\`\`\`
1. not a step
# not a heading
\`\`\`
<!-- hoja-managed:start -->`,
);
assert.equal(brief.goal, "Pay is reachable in three steps on a phone.");
assert.deepEqual(
  brief.blocks.map((block) => [block.type, block.title ?? null]),
  [
    ["text", null],
    ["steps", "Plan"],
    ["checklist", "Acceptance criteria"],
    ["text", "Notes"],
  ],
);
assert.equal(brief.blocks[0].text, "People leave at the address step.");
assert.deepEqual(brief.blocks[1].items, [
  { label: "Merge address and shipping" },
  { label: "Fold review into the pay sheet" },
]);
assert.deepEqual(brief.blocks[2].items, [
  { label: "Address and shipping share one step", done: true },
  { label: "No step scrolls at 390px on any phone", done: false },
]);
assert.ok(brief.blocks[3].text.includes("1. not a step"));
assert.ok(!JSON.stringify(brief).includes("hoja-managed"));

// What a plugin files: a heading and a checklist, no opening sentence. The title above the
// brief is the goal, so the brief does not repeat it.
const filed = briefFromText(
  "Merge PR #572",
  "## Acceptance criteria\n\n- [ ] Is it merged?\n- [ ] Does it render?",
);
assert.equal(filed.goal, "");
assert.deepEqual(filed.blocks, [
  {
    type: "checklist",
    title: "Acceptance criteria",
    items: [
      { label: "Is it merged?", done: false },
      { label: "Does it render?", done: false },
    ],
  },
]);

// A "Goal" section gives the goal and is not repeated; a long opening is cut at a sentence
// and kept whole below it.
assert.equal(
  briefFromText("T", "**Goal**\n\nShip it.\n\n**Context**\n\nBecause.").goal,
  "Ship it.",
);
const long = `${"First sentence that is long enough to stand alone as a goal. "}${"More words. ".repeat(40)}`;
const cut = briefFromText("T", long);
assert.equal(
  cut.goal,
  "First sentence that is long enough to stand alone as a goal.",
);
assert.equal(cut.blocks[0].type, "text");
// The goal's sentence is not said again in the passage under it.
assert.ok(cut.blocks[0].text.startsWith("More words."));
assert.ok(!cut.blocks[0].text.includes("First sentence"));

// Never more blocks than a brief holds, and nothing is dropped.
const many = briefFromText(
  "T",
  Array.from({ length: 20 }, (_, i) => `## S${i}\n\nBody ${i}.`).join("\n\n"),
);
assert.equal(many.blocks.length, 12);
assert.ok(many.blocks[11].text.includes("Body 19."));
// A name keeps its underscores; bold marks written with them still go.
const named = briefFromText(
  "T",
  "`has_service` pipes into grep under __pipefail__.\n\n- [ ] Ship behind checkout_v3",
);
assert.equal(named.goal, "has_service pipes into grep under pipefail.");
assert.equal(named.blocks[0].items[0].label, "Ship behind checkout_v3");
console.log("brief from text: ok");
