import { useEffect, useState } from "react";
import { marked } from "marked";

// Renders DraftDeck_HQ_How_To_Use.md (served verbatim by the API from the project
// root) as themed HTML. The file is rendered as written — not rewritten here.
export function HowToUse() {
  const [html, setHtml] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/v2/how-to-use")
      .then((r) => { if (!r.ok) throw new Error(`${r.status}`); return r.json(); })
      .then((d) => setHtml(marked.parse(d.markdown, { async: false }) as string))
      .catch((e) => setError(String(e)));
  }, []);

  return (
    <div className="howto-scroll">
      <article className="howto">
        {error && <p>Could not load the guide ({error}).</p>}
        {!error && html == null && <p className="skeleton">Loading…</p>}
        {html != null && <div dangerouslySetInnerHTML={{ __html: html }} />}
      </article>
    </div>
  );
}
