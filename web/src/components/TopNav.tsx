export type Page = "board" | "howto";

export function TopNav({ page, onNavigate }: { page: Page; onNavigate: (p: Page) => void }) {
  const link = (p: Page, label: string) => (
    <a role="link" tabIndex={0} aria-current={page === p ? "page" : undefined}
      onClick={() => onNavigate(p)}
      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onNavigate(p); } }}>
      {label}
    </a>
  );
  return (
    <div className="topnav">
      <div className="brand">
        <h1>DraftDeck HQ</h1>
        <div className="subhead">
          How good is each NFL Draft prospect likely to become — with honest odds and a confidence range.
        </div>
      </div>
      <nav className="nav" aria-label="Primary">
        {link("board", "Board")}
        {link("howto", "How to use")}
      </nav>
    </div>
  );
}
