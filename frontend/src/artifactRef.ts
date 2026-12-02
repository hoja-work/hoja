/* The artifact link line (HOJA-1038).
 *
 * A description written against a Hoja server that stores artifacts opens with the artifact's
 * viewer link on a line of its own: `[Title](/workspace/artifacts/<id>)`, with `?v=<n>` for one
 * version. This server has no artifact store, so the line is shown as the link it is and the
 * text after it is the task's body. The same link inside a sentence is ordinary Markdown. */

const LINE =
  /^[ \t]*\[[^\]\n]*\]\(\/workspace\/artifacts\/[A-Za-z0-9_-]{1,64}(?:\?v=\d{1,6})?\)[ \t]*$/;

export interface ArtifactLead {
  /** The link line, as written. */
  line: string;
  /** The description after that line. */
  rest: string;
}

/** A description that opens with an artifact link line, split at it. Null for any other text. */
export function splitArtifactLine(
  text: string | null | undefined,
): ArtifactLead | null {
  const lines = (text ?? "").replace(/\r\n?/g, "\n").split("\n");
  const first = lines.findIndex((line) => line.trim());
  if (first < 0 || !LINE.test(lines[first])) return null;
  return {
    line: lines[first].trim(),
    rest: lines
      .slice(first + 1)
      .join("\n")
      .trim(),
  };
}
