import { Fragment } from "react";

/**
 * Minimal markdown renderer — enough for **bold**, *italic*, inline `code`,
 * fenced ```code blocks```, headings (#–###), bullet lists, and links.
 * Avoids pulling a full markdown library to keep the bundle small for now.
 * Swap to `react-markdown` later if you need full CommonMark.
 */
export function Markdown({ source }: { source: string }) {
  // Extract fenced code blocks first to avoid inline mangling.
  const blocks = source.split(/```(\w+)?\n([\s\S]*?)```/g);
  const out: React.ReactNode[] = [];
  for (let i = 0; i < blocks.length; i += 3) {
    const text = blocks[i];
    if (text) out.push(<RenderBlock key={`t${i}`} text={text} />);
    const lang = blocks[i + 1];
    const code = blocks[i + 2];
    if (code !== undefined) {
      out.push(
        <pre
          key={`c${i}`}
          className="my-3 rounded-lg border border-border/60 bg-card/70 p-3 text-xs font-mono overflow-x-auto"
        >
          {lang && (
            <div className="mb-1 text-[10px] uppercase tracking-wider text-muted-foreground">
              {lang}
            </div>
          )}
          <code>{code.trim()}</code>
        </pre>
      );
    }
  }
  return <div className="text-sm leading-relaxed space-y-2">{out}</div>;
}

function RenderBlock({ text }: { text: string }) {
  const lines = text.split("\n");
  const blocks: React.ReactNode[] = [];
  let buffer: string[] = [];
  let listBuffer: string[] = [];
  let key = 0;

  const flushBuffer = () => {
    if (!buffer.length) return;
    blocks.push(
      <p key={`p${key++}`}>
        <InlineMd text={buffer.join(" ")} />
      </p>
    );
    buffer = [];
  };
  const flushList = () => {
    if (!listBuffer.length) return;
    blocks.push(
      <ul key={`u${key++}`} className="list-disc pl-5 space-y-1">
        {listBuffer.map((li, i) => (
          <li key={i}>
            <InlineMd text={li} />
          </li>
        ))}
      </ul>
    );
    listBuffer = [];
  };

  for (const raw of lines) {
    const line = raw.replace(/\s+$/, "");
    if (!line.trim()) {
      flushBuffer();
      flushList();
      continue;
    }
    if (/^#{1,3}\s/.test(line)) {
      flushBuffer();
      flushList();
      const level = (line.match(/^#+/)?.[0].length || 1) as 1 | 2 | 3;
      const content = line.replace(/^#+\s/, "");
      const cls =
        level === 1
          ? "text-base font-semibold mt-1"
          : level === 2
          ? "text-sm font-semibold mt-1"
          : "text-xs font-semibold uppercase tracking-wider text-muted-foreground";
      blocks.push(
        <p key={`h${key++}`} className={cls}>
          <InlineMd text={content} />
        </p>
      );
      continue;
    }
    if (/^[-*]\s/.test(line)) {
      flushBuffer();
      listBuffer.push(line.replace(/^[-*]\s/, ""));
      continue;
    }
    buffer.push(line);
  }
  flushBuffer();
  flushList();
  return <Fragment>{blocks}</Fragment>;
}

function InlineMd({ text }: { text: string }) {
  // Order matters: code → bold → italic → link
  const tokens: React.ReactNode[] = [];
  let i = 0;
  const re =
    /(`[^`]+`)|(\*\*[^*]+\*\*)|(\*[^*]+\*)|(\[[^\]]+\]\([^)]+\))/g;
  let match: RegExpExecArray | null;
  let k = 0;
  while ((match = re.exec(text))) {
    if (match.index > i) tokens.push(text.slice(i, match.index));
    const tok = match[0];
    if (tok.startsWith("`")) {
      tokens.push(
        <code
          key={k++}
          className="rounded bg-muted px-1 py-0.5 text-[12px] font-mono"
        >
          {tok.slice(1, -1)}
        </code>
      );
    } else if (tok.startsWith("**")) {
      tokens.push(
        <strong key={k++} className="font-semibold text-foreground">
          {tok.slice(2, -2)}
        </strong>
      );
    } else if (tok.startsWith("*")) {
      tokens.push(<em key={k++}>{tok.slice(1, -1)}</em>);
    } else if (tok.startsWith("[")) {
      const m = tok.match(/\[([^\]]+)\]\(([^)]+)\)/);
      if (m) {
        tokens.push(
          <a
            key={k++}
            href={m[2]}
            target="_blank"
            rel="noopener noreferrer"
            className="text-primary underline-offset-2 hover:underline"
          >
            {m[1]}
          </a>
        );
      }
    }
    i = match.index + tok.length;
  }
  if (i < text.length) tokens.push(text.slice(i));
  return <>{tokens}</>;
}
