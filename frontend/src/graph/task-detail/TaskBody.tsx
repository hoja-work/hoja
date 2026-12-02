/* A task's body is a brief (HOJA-1038).
 *
 * A task with a text description shows that text laid out as a brief (`briefFromText`), so every
 * task reads the same way; nothing stored is rewritten. Edit text under the brief opens the text
 * for editing. A description that opens with an artifact link line keeps that line as a link
 * above the brief, which is built from the text after it. */

import { useEffect, useMemo, useState } from "react";
import { Pencil } from "lucide-react";
import { Brief } from "../../agent-panel/components/Brief";
import { splitArtifactLine } from "../../artifactRef";
import { Markdown } from "../../markdown";
import { briefFromText } from "./briefFromText";

const ACTION =
  "inline-flex min-h-7 items-center gap-1 rounded-lg border-0 bg-transparent px-2 text-sm text-muted transition-colors duration-150 hover:bg-subtle hover:text-foreground hover:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent shell-phone:min-h-11 pointer-coarse:min-h-11";

export function TaskBody({
  taskId,
  title,
  description,
  ready,
  children,
}: {
  taskId: string;
  title: string;
  description: string | null | undefined;
  /** The description has loaded; until then the field shows its own loading state. */
  ready: boolean;
  /** The editable text: shown for a task with no body yet, and while the text is edited. */
  children: React.ReactNode;
}) {
  const [editing, setEditing] = useState(false);
  useEffect(() => setEditing(false), [taskId]);
  const lead = useMemo(() => splitArtifactLine(description), [description]);
  const brief = useMemo(
    () => (ready ? briefFromText(title, lead ? lead.rest : description) : null),
    [ready, title, lead, description],
  );
  if (!brief && !(ready && lead)) return <>{children}</>;
  if (editing)
    return (
      <section
        aria-label="Brief"
        className="flex min-w-0 flex-col gap-1"
        data-task-body="editing"
      >
        {children}
        <button
          type="button"
          className={`${ACTION} -ml-2 self-start`}
          data-task-body-done=""
          onClick={() => setEditing(false)}
        >
          Show as a brief
        </button>
      </section>
    );
  return (
    <section
      aria-label="Brief"
      className="flex min-w-0 flex-col gap-1"
      data-task-body="text"
    >
      {lead && (
        <div className="min-w-0" data-task-body-link="">
          <Markdown text={lead.line} />
        </div>
      )}
      {brief && <Brief goal={brief.goal} blocks={brief.blocks} />}
      <button
        type="button"
        className={`${ACTION} -ml-2 self-start`}
        data-task-body-edit=""
        onClick={() => setEditing(true)}
      >
        <Pencil className="size-3.5" aria-hidden="true" />
        Edit text
      </button>
    </section>
  );
}
