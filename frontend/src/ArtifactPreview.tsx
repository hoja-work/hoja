// In-app preview for artifacts (attachments): images and PDFs open in a popup instead of
// navigating to the hosted URL. The popup docks to the right half of the screen and can be
// expanded to fullscreen. It closes on Escape, on a click outside, and with the close button;
// the hosted URL stays reachable through "Open in new tab".
import { useEffect, useState, type ReactNode, type MouseEvent } from "react";
import { Dialog as DialogPrimitive } from "radix-ui";
import { ExternalLink, Maximize2, Minimize2, X } from "lucide-react";
import { buttonClass } from "./components/ui/button";
import { authHeaders } from "./markdown";

export type PreviewableArtifact = {
  url: string;
  title?: string | null;
  contentType?: string | null;
};

export type ArtifactPreviewKind = "image" | "pdf";

const IMAGE_PATH = /\.(png|jpe?g|gif|webp|avif|bmp|svg)$/i;
const PDF_PATH = /\.pdf$/i;

/* The recorded content type is the truth; the URL path is only the fallback for external
 * links and for rows created before the type was stored. Query and fragment are stripped so
 * `/shot.png?v=2` still reads as an image. Returns null for types the popup does not render,
 * so those keep opening the hosted URL as before. */
export function artifactPreviewKind(
  a: PreviewableArtifact,
): ArtifactPreviewKind | null {
  const type = (a.contentType || "").split(";")[0].trim().toLowerCase();
  if (type) {
    if (type.startsWith("image/")) return "image";
    if (type === "application/pdf") return "pdf";
    return null;
  }
  const path = (a.url || "").split(/[?#]/)[0];
  if (IMAGE_PATH.test(path)) return "image";
  if (PDF_PATH.test(path)) return "pdf";
  return null;
}

/* A click that asks for something other than "show it here" (new tab, new window, download)
 * keeps the browser's own behavior on the link. */
export function isPlainClick(e: {
  button: number;
  metaKey: boolean;
  ctrlKey: boolean;
  shiftKey: boolean;
  altKey: boolean;
}): boolean {
  return !(e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey);
}

/* Wraps an attachment's thumbnail or icon so a click opens the popup. Rows whose type the popup
 * does not render keep their plain content. */
export function ArtifactTrigger({
  enabled,
  label,
  onOpen,
  children,
}: {
  enabled: boolean;
  label: string;
  onOpen: (e: MouseEvent) => void;
  children: ReactNode;
}) {
  if (!enabled) return <>{children}</>;
  return (
    <button
      type="button"
      className="flex flex-none cursor-zoom-in items-center justify-center bg-transparent p-0"
      aria-label={label}
      onClick={onOpen}
    >
      {children}
    </button>
  );
}

/* Uploads are served with `X-Frame-Options: DENY` and a sandboxing CSP, and need the caller's
 * credentials, so a plain <iframe src> would be refused. The bytes are fetched with the app's
 * auth and shown from a same-origin blob: URL, forced to application/pdf so nothing but the
 * browser's PDF viewer can ever render them. */
function usePdfBlobUrl(url: string, enabled: boolean) {
  const [state, setState] = useState<{
    src: string | null;
    error: boolean;
  }>({ src: null, error: false });
  useEffect(() => {
    if (!enabled) return;
    const ctrl = new AbortController();
    let objectUrl: string | null = null;
    setState({ src: null, error: false });
    fetch(url, {
      credentials: "include",
      headers: authHeaders(),
      signal: ctrl.signal,
    })
      .then((r) => {
        if (!r.ok) throw new Error(String(r.status));
        return r.arrayBuffer();
      })
      .then((buf) => {
        objectUrl = URL.createObjectURL(
          new Blob([buf], { type: "application/pdf" }),
        );
        setState({ src: objectUrl, error: false });
      })
      .catch((err) => {
        if (ctrl.signal.aborted || err?.name === "AbortError") return;
        setState({ src: null, error: true });
      });
    return () => {
      ctrl.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [url, enabled]);
  return state;
}

export function ArtifactPreview({
  artifact,
  onClose,
}: {
  artifact: PreviewableArtifact | null;
  onClose: () => void;
}) {
  const [full, setFull] = useState(false);
  const url = artifact?.url ?? "";
  const kind = artifact ? artifactPreviewKind(artifact) : null;
  const title = artifact?.title || "Preview";
  const pdf = usePdfBlobUrl(url, kind === "pdf");
  const [imageBroken, setImageBroken] = useState(false);

  // Each artifact opens at half screen; the last sizing choice does not leak into the next one.
  useEffect(() => {
    setFull(false);
    setImageBroken(false);
  }, [url]);

  const open = Boolean(artifact && kind);
  const iconButton = buttonClass({
    variant: "ghost",
    size: "icon",
    className: "text-muted-foreground",
  });

  return (
    <DialogPrimitive.Root
      open={open}
      onOpenChange={(next) => {
        if (!next) onClose();
      }}
    >
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay
          className="fixed inset-0 z-50 bg-black/40 state-open:animate-fade-in state-closed:animate-fade-out"
          data-testid="artifact-preview-overlay"
        />
        <DialogPrimitive.Content
          data-testid="artifact-preview"
          data-size={full ? "full" : "half"}
          className={
            "fixed z-50 flex flex-col overflow-hidden border-line bg-popover text-popover-foreground shadow-2xl outline-none " +
            (full
              ? "inset-0"
              : "inset-y-0 right-0 w-1/2 border-l shell-phone:w-full shell-phone:border-l-0")
          }
        >
          <div className="flex items-center gap-2 border-b border-line p-4">
            <DialogPrimitive.Title className="min-w-0 flex-1 truncate font-semibold text-foreground">
              {title}
            </DialogPrimitive.Title>
            <DialogPrimitive.Description className="sr-only">
              Preview of {title}
            </DialogPrimitive.Description>
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className={iconButton}
              aria-label="Open in new tab"
              title="Open in new tab"
            >
              <ExternalLink className="size-4" aria-hidden="true" />
            </a>
            <button
              type="button"
              className={iconButton}
              aria-pressed={full}
              aria-label={full ? "Show at half screen" : "Show fullscreen"}
              title={full ? "Show at half screen" : "Show fullscreen"}
              onClick={() => setFull((f) => !f)}
            >
              {full ? (
                <Minimize2 className="size-4" aria-hidden="true" />
              ) : (
                <Maximize2 className="size-4" aria-hidden="true" />
              )}
            </button>
            <DialogPrimitive.Close
              className={iconButton}
              aria-label="Close preview"
              title="Close"
            >
              <X className="size-4" aria-hidden="true" />
            </DialogPrimitive.Close>
          </div>
          <div className="flex min-h-0 flex-1 items-center justify-center bg-subtle">
            {kind === "image" && !imageBroken && (
              <img
                src={url}
                alt={title}
                className="max-h-full max-w-full object-contain"
                onError={() => setImageBroken(true)}
              />
            )}
            {kind === "pdf" && pdf.src && (
              <iframe
                src={pdf.src}
                title={title}
                className="size-full border-0 bg-white"
              />
            )}
            {kind === "pdf" && !pdf.src && !pdf.error && (
              <p className="p-4 text-muted-foreground" role="status">
                Loading preview…
              </p>
            )}
            {((kind === "pdf" && pdf.error) ||
              (kind === "image" && imageBroken)) && (
              <p className="p-4 text-muted-foreground" role="alert">
                This file could not be previewed. Use “Open in new tab” to view
                it.
              </p>
            )}
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
