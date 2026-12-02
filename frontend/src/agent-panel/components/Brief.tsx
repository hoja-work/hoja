import {
  ArrowRight,
  Check,
  CircleAlert,
  CircleCheck,
  Info,
  Minus,
  TriangleAlert,
} from "lucide-react";
import type { ReactNode } from "react";
import { Markdown } from "../../markdown";

/* A brief: a task, a plan or a result explained at a glance (HOJA-1038).
 *
 * Its author supplies content, never markup: one sentence of goal and a few blocks. The layout,
 * the type and the colour are decided here once, so every brief reads the same way in both
 * themes and at phone width, wherever it is shown. */

type Tone = "neutral" | "good" | "warn" | "bad";

export type BriefBlock =
  | {
      type: "steps";
      title?: string | null;
      items: {
        label: string;
        detail?: string | null;
        state?: "done" | "now" | "next";
      }[];
    }
  | {
      type: "compare";
      before: { label: string; items: string[] };
      after: { label: string; items: string[] };
    }
  | {
      type: "checklist";
      title?: string | null;
      items: { label: string; done?: boolean }[];
    }
  | { type: "facts"; items: { label: string; value: string; tone?: Tone }[] }
  | { type: "flow"; title?: string | null; items: string[] }
  | { type: "note"; tone?: "info" | "good" | "warn" | "bad"; text: string }
  | { type: "text"; title?: string | null; text: string };

const VALUE_TONE: Record<Tone, string> = {
  neutral: "text-foreground",
  good: "text-emerald-600 dark:text-emerald-400",
  warn: "text-amber-600 dark:text-amber-400",
  bad: "text-red-600 dark:text-red-400",
};

function BlockTitle({ children }: { children?: string | null }) {
  return children ? (
    <h5 className="m-0 text-xs font-medium text-muted">{children}</h5>
  ) : null;
}

/* An ordered path. The marker column carries the state and a line joins the markers, so the
 * eye runs down the path before it reads a word. */
function Steps({ title, items }: Extract<BriefBlock, { type: "steps" }>) {
  return (
    <div className="flex min-w-0 flex-col gap-2">
      <BlockTitle>{title}</BlockTitle>
      <ol className="m-0 flex list-none flex-col p-0">
        {items.map((item, i) => {
          const state = item.state ?? "next";
          const last = i === items.length - 1;
          return (
            <li key={`${i}-${item.label}`} className="flex min-w-0 gap-3">
              <div className="flex shrink-0 flex-col items-center">
                <span
                  className={`flex size-6 items-center justify-center rounded-full text-xs font-medium tabular-nums ${
                    state === "done"
                      ? "bg-emerald-600 text-white dark:bg-emerald-500 dark:text-black"
                      : state === "now"
                        ? "bg-foreground text-panel"
                        : "border border-line bg-panel text-muted"
                  }`}
                  aria-hidden="true"
                >
                  {state === "done" ? <Check className="size-3.5" /> : i + 1}
                </span>
                {!last && (
                  <span
                    className={`w-px flex-1 ${state === "done" ? "bg-emerald-600/40 dark:bg-emerald-500/40" : "bg-line"}`}
                    aria-hidden="true"
                  />
                )}
              </div>
              <div
                className={`flex min-w-0 flex-1 flex-col ${last ? "" : "pb-3"}`}
              >
                <span
                  className={`min-w-0 pt-0.5 text-sm wrap-anywhere ${
                    state === "next"
                      ? "text-foreground"
                      : state === "now"
                        ? "font-medium text-foreground"
                        : "text-muted"
                  }`}
                >
                  {item.label}
                  {state === "now" && (
                    <span className="ml-2 rounded-full bg-subtle px-2 text-xs font-normal text-muted">
                      Now
                    </span>
                  )}
                  <span className="sr-only">
                    {state === "done" ? " (done)" : ""}
                  </span>
                </span>
                {item.detail && (
                  <span className="min-w-0 text-sm text-muted wrap-anywhere">
                    {item.detail}
                  </span>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function Side({
  label,
  items,
  after,
}: {
  label: string;
  items: string[];
  after: boolean;
}) {
  return (
    <div
      className={`flex min-w-0 flex-1 basis-52 flex-col gap-2 rounded-lg p-3 ${
        after
          ? "bg-emerald-500/10 ring-1 ring-emerald-600/25 dark:ring-emerald-400/25"
          : "bg-subtle"
      }`}
    >
      <span
        className={`text-xs font-medium ${after ? "text-emerald-700 dark:text-emerald-300" : "text-muted"}`}
      >
        {label}
      </span>
      <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
        {items.map((item, i) => (
          <li
            key={`${i}-${item}`}
            className={`flex min-w-0 gap-2 text-sm ${after ? "text-foreground" : "text-muted"}`}
          >
            {after ? (
              <Check
                className="mt-0.5 size-4 shrink-0 text-emerald-600 dark:text-emerald-400"
                aria-hidden="true"
              />
            ) : (
              <Minus className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            )}
            <span className="min-w-0 wrap-anywhere">{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Checklist({
  title,
  items,
}: Extract<BriefBlock, { type: "checklist" }>) {
  const done = items.filter((item) => item.done).length;
  return (
    <div className="flex min-w-0 flex-col gap-2">
      <div className="flex min-w-0 items-baseline justify-between gap-3">
        <BlockTitle>{title ?? "Done when"}</BlockTitle>
        {done > 0 && (
          <span className="shrink-0 text-xs text-muted tabular-nums">
            {done} of {items.length}
          </span>
        )}
      </div>
      <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
        {items.map((item, i) => (
          <li key={`${i}-${item.label}`} className="flex min-w-0 gap-2 text-sm">
            <span
              className={`mt-0.5 flex size-4 shrink-0 items-center justify-center rounded-sm ${
                item.done
                  ? "bg-emerald-600 text-white dark:bg-emerald-500 dark:text-black"
                  : "border border-line bg-panel"
              }`}
              aria-hidden="true"
            >
              {item.done && <Check className="size-3" />}
            </span>
            <span
              className={`min-w-0 wrap-anywhere ${item.done ? "text-muted" : "text-foreground"}`}
            >
              {item.label}
              <span className="sr-only">{item.done ? " (done)" : ""}</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Facts({ items }: Extract<BriefBlock, { type: "facts" }>) {
  return (
    <dl className="m-0 flex flex-wrap gap-x-6 gap-y-3">
      {items.map((item, i) => (
        <div
          key={`${i}-${item.label}`}
          className="flex min-w-0 flex-col gap-0.5"
        >
          <dt className="text-xs text-muted">{item.label}</dt>
          <dd
            className={`m-0 min-w-0 text-sm font-medium tabular-nums wrap-anywhere ${VALUE_TONE[item.tone ?? "neutral"]}`}
          >
            {item.value}
          </dd>
        </div>
      ))}
    </dl>
  );
}

function Flow({ title, items }: Extract<BriefBlock, { type: "flow" }>) {
  return (
    <div className="flex min-w-0 flex-col gap-2">
      <BlockTitle>{title}</BlockTitle>
      <ol className="m-0 flex list-none flex-wrap items-center gap-x-1 gap-y-2 p-0">
        {items.map((item, i) => {
          const last = i === items.length - 1;
          return (
            /* The arrow leads its stage, so a wrapped line never ends on one. */
            <li
              key={`${i}-${item}`}
              className="flex min-w-0 items-center gap-1"
            >
              {i > 0 && (
                <ArrowRight
                  className="size-4 shrink-0 text-muted"
                  aria-hidden="true"
                />
              )}
              <span
                className={`min-w-0 rounded-full px-3 py-1 text-sm wrap-anywhere ${
                  last
                    ? "bg-foreground font-medium text-panel"
                    : "bg-subtle text-foreground"
                }`}
              >
                {item}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

const NOTE: Record<
  "info" | "good" | "warn" | "bad",
  { box: string; icon: ReactNode }
> = {
  info: {
    box: "bg-subtle text-foreground",
    icon: <Info className="mt-0.5 size-4 shrink-0 text-muted" />,
  },
  good: {
    box: "bg-emerald-500/10 text-foreground",
    icon: (
      <CircleCheck className="mt-0.5 size-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
    ),
  },
  warn: {
    box: "bg-amber-500/10 text-foreground",
    icon: (
      <TriangleAlert className="mt-0.5 size-4 shrink-0 text-amber-600 dark:text-amber-400" />
    ),
  },
  bad: {
    box: "bg-red-500/10 text-foreground",
    icon: (
      <CircleAlert className="mt-0.5 size-4 shrink-0 text-red-600 dark:text-red-400" />
    ),
  },
};

function Block({ block }: { block: BriefBlock }) {
  switch (block.type) {
    case "steps":
      return <Steps {...block} />;
    case "compare":
      return (
        <div className="flex min-w-0 flex-wrap items-stretch gap-2">
          <Side {...block.before} after={false} />
          <Side {...block.after} after />
        </div>
      );
    case "checklist":
      return <Checklist {...block} />;
    case "facts":
      return <Facts {...block} />;
    case "flow":
      return <Flow {...block} />;
    case "text":
      return (
        <div className="flex min-w-0 flex-col gap-2">
          <BlockTitle>{block.title}</BlockTitle>
          <Markdown text={block.text} />
        </div>
      );
    case "note": {
      const tone = NOTE[block.tone ?? "info"];
      return (
        <p
          className={`m-0 flex min-w-0 gap-2 rounded-lg px-3 py-2 text-sm ${tone.box}`}
        >
          <span aria-hidden="true">{tone.icon}</span>
          <span className="min-w-0 wrap-anywhere">{block.text}</span>
        </p>
      );
    }
  }
}

export function Brief({
  title,
  goal,
  blocks,
}: {
  title?: string | null;
  goal: string;
  blocks: BriefBlock[];
}) {
  return (
    <section
      className="flex min-w-0 flex-col gap-4 rounded-xl border border-line bg-panel p-4"
      aria-label={title || "Brief"}
      data-brief=""
    >
      {(title || goal) && (
        <header className="flex min-w-0 flex-col gap-1">
          {title && (
            <h4 className="m-0 min-w-0 text-xs font-medium text-muted wrap-anywhere">
              {title}
            </h4>
          )}
          {goal && (
            <p className="m-0 min-w-0 text-base leading-snug font-medium text-foreground wrap-anywhere">
              {goal}
            </p>
          )}
        </header>
      )}
      {blocks.map((block, i) => (
        <Block key={`${i}-${block.type}`} block={block} />
      ))}
    </section>
  );
}
