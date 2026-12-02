/* A task's text description is shown as a brief (HOJA-1038): this reads the Markdown and lays it
 * out, without changing what is stored. The first paragraph is the goal, a task list is a
 * checklist, a numbered list is a path of steps, and everything else stays the passage it was,
 * under its own heading. */

import type { BriefBlock } from "../../agent-panel/components/Brief";

export interface TextBrief {
  goal: string;
  blocks: BriefBlock[];
}

const GOAL_MAX = 280;
const MAX_BLOCKS = 12;
const HEADING = /^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$/;
const BOLD_HEADING = /^\s*\*\*([^*]+)\*\*:?\s*$/;
const CHECK = /^\s*[-*+]\s+\[([ xX])\]\s+(.*)$/;
const ORDERED = /^\s*\d+[.)]\s+(.*)$/;
const FENCE = /^\s*(```|~~~)/;

const plain = (text: string) =>
  text
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    // Emphasis and code marks go; an underscore stays, because it is far more often part of
    // a name (has_service, checkout_v3) than a mark, and a mangled name is a wrong name.
    .replace(/(\*\*|__)(?=\S)([\s\S]*?\S)\1/g, "$2")
    .replace(/[*`]/g, "")
    .replace(/\s+/g, " ")
    .trim();

const clip = (text: string, max: number) =>
  text.length > max ? `${text.slice(0, max - 1).trimEnd()}…` : text;

/** A goal cut at its first sentence when the paragraph is long; what follows that sentence is
 * returned to be shown below it, so nothing is said twice and nothing is lost. */
function splitGoal(paragraph: string): { goal: string; rest: string } {
  if (plain(paragraph).length <= GOAL_MAX)
    return { goal: plain(paragraph), rest: "" };
  const sentence = /^([\s\S]{40,}?[.!?])\s+(?=\S)/.exec(paragraph);
  if (sentence && plain(sentence[1]).length <= GOAL_MAX)
    return {
      goal: plain(sentence[1]),
      rest: paragraph.slice(sentence[0].length).trim(),
    };
  return { goal: clip(plain(paragraph), GOAL_MAX), rest: paragraph };
}

type Run =
  | { kind: "check"; items: { label: string; done: boolean }[] }
  | { kind: "ordered"; items: string[] }
  | { kind: "text"; lines: string[] };

/** A section's lines as runs of one kind: a task list, a numbered list, or prose. */
function runs(lines: string[]): Run[] {
  const out: Run[] = [];
  let fenced = false;
  for (const line of lines) {
    const last = out[out.length - 1];
    if (FENCE.test(line)) fenced = !fenced;
    const check = fenced ? null : CHECK.exec(line);
    const ordered = fenced || check ? null : ORDERED.exec(line);
    if (check) {
      const item = { label: plain(check[2]), done: check[1] !== " " };
      if (last?.kind === "check") last.items.push(item);
      else out.push({ kind: "check", items: [item] });
    } else if (ordered) {
      if (last?.kind === "ordered") last.items.push(plain(ordered[1]));
      else out.push({ kind: "ordered", items: [plain(ordered[1])] });
    } else if (
      /^\s+\S/.test(line) &&
      !fenced &&
      (last?.kind === "check" || last?.kind === "ordered")
    ) {
      // A wrapped line of the item above it.
      const items = last.items;
      const tail = items[items.length - 1];
      if (typeof tail === "string")
        (items as string[])[items.length - 1] = `${tail} ${plain(line)}`;
      else tail.label = `${tail.label} ${plain(line)}`;
    } else if (last?.kind === "text") last.lines.push(line);
    else if (line.trim() || fenced) out.push({ kind: "text", lines: [line] });
  }
  return out;
}

/** A numbered item as a step. A long one leads with its first clause; what follows that clause
 * is the detail, so the step is not said twice. One with no clause to cut at keeps its whole
 * text as the detail under a shortened label. */
function stepOf(item: string): { label: string; detail?: string } {
  if (item.length <= 90) return { label: item };
  const head = item.split(/[.:;]\s/)[0];
  if (head.length > 90)
    return { label: clip(head, 90), detail: clip(item, 200) };
  const rest = item
    .slice(head.length)
    .replace(/^[.:;]\s*/, "")
    .trim();
  return rest ? { label: head, detail: clip(rest, 200) } : { label: head };
}

function blocksOf(title: string | null, lines: string[]): BriefBlock[] {
  const blocks: BriefBlock[] = [];
  let named = false;
  const name = () => {
    if (named || !title) return null;
    named = true;
    return clip(plain(title), 60);
  };
  for (const run of runs(lines)) {
    if (run.kind === "check") {
      for (let i = 0; i < run.items.length; i += 10)
        blocks.push({
          type: "checklist",
          title: name() ?? (blocks.length || i ? null : "Done when"),
          items: run.items
            .slice(i, i + 10)
            .map((item) => ({ ...item, label: clip(item.label, 160) })),
        });
    } else if (run.kind === "ordered" && run.items.length <= 8) {
      blocks.push({
        type: "steps",
        title: name(),
        items: run.items.map(stepOf),
      });
    } else {
      const text = (
        run.kind === "ordered"
          ? run.items.map((item, i) => `${i + 1}. ${item}`)
          : run.lines
      )
        .join("\n")
        .trim();
      if (text)
        blocks.push({ type: "text", title: name(), text: text.slice(0, 4000) });
    }
  }
  return blocks;
}

/** The brief a text description is shown as, or null when there is nothing to show. */
export function briefFromText(
  _title: string,
  description: string | null | undefined,
): TextBrief | null {
  const text = (description ?? "")
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/\r\n?/g, "\n")
    .trim();
  if (!text) return null;
  // Sections: what comes before the first heading, then one per heading.
  const sections: { title: string | null; lines: string[] }[] = [
    { title: null, lines: [] },
  ];
  let fenced = false;
  for (const line of text.split("\n")) {
    if (FENCE.test(line)) fenced = !fenced;
    const heading = fenced
      ? null
      : (HEADING.exec(line) ?? BOLD_HEADING.exec(line));
    if (heading) sections.push({ title: heading[1], lines: [] });
    else sections[sections.length - 1].lines.push(line);
  }
  // The goal is the first paragraph: of the opening, or of a section called Goal.
  let goal = "";
  const lead =
    sections.find((s) => s.title && /^goal\b/i.test(plain(s.title))) ??
    sections[0];
  const first = lead.lines.findIndex((line) => line.trim());
  if (
    first >= 0 &&
    !CHECK.test(lead.lines[first]) &&
    !ORDERED.test(lead.lines[first]) &&
    !/^\s*([-*+>|]|```|~~~)/.test(lead.lines[first])
  ) {
    let end = first;
    while (end < lead.lines.length && lead.lines[end].trim()) end++;
    const split = splitGoal(lead.lines.slice(first, end).join(" "));
    goal = split.goal;
    lead.lines.splice(first, end - first, ...(split.rest ? [split.rest] : []));
    if (lead.title && /^goal\b/i.test(plain(lead.title))) lead.title = null;
  }
  let blocks = sections.flatMap((s) => blocksOf(s.title, s.lines));
  if (blocks.length > MAX_BLOCKS) {
    // More sections than a brief holds: the tail stays readable as one passage.
    const tail = blocks.slice(MAX_BLOCKS - 1);
    blocks = [
      ...blocks.slice(0, MAX_BLOCKS - 1),
      {
        type: "text",
        title: null,
        text: tail
          .map((block) =>
            block.type === "text"
              ? `${block.title ? `**${block.title}**\n\n` : ""}${block.text}`
              : block.type === "checklist"
                ? block.items
                    .map((item) => `- [${item.done ? "x" : " "}] ${item.label}`)
                    .join("\n")
                : block.type === "steps"
                  ? block.items
                      .map((item, i) => `${i + 1}. ${item.label}`)
                      .join("\n")
                  : "",
          )
          .filter(Boolean)
          .join("\n\n")
          .slice(0, 4000),
      },
    ];
  }
  // With no opening sentence the title above the brief is the goal; it is not said twice.
  return goal || blocks.length ? { goal, blocks } : null;
}
