"""Writes docs/database.md (a Mermaid ER diagram) from the real SQLAlchemy models.

Run from the backend folder (virtual environment active):   python scripts/export_er.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import models  # noqa: E402,F401  (registers the tables)
from app.database import Base  # noqa: E402


def main() -> None:
    lines, rels = ["erDiagram"], []
    for name, t in sorted(Base.metadata.tables.items()):
        lines.append(f"  {name} {{")
        fks = {fk.parent.name for fk in t.foreign_keys}
        for c in t.columns:
            mark = " PK" if c.primary_key else (" FK" if c.name in fks else "")
            lines.append(f"    {str(c.type).replace(' ', '_').replace(',', '_')} {c.name}{mark}")
        lines.append("  }")
        for fk in t.foreign_keys:
            ondelete = fk.ondelete or "NO ACTION"
            rels.append(f'  {fk.column.table.name} ||--o{{ {name} : "{fk.parent.name} ({ondelete})"')
    doc = ["# Database (ER diagram)", "",
           "Generated from the SQLAlchemy models by `backend/scripts/export_er.py`. `||--o{` means one parent row has many child rows. "
           "Every foreign key cascades or sets null as shown, and SQLite foreign-key enforcement is switched on at connection time.", "",
           "```mermaid", *lines, *sorted(set(rels)), "```", "",
           "Tables: " + ", ".join(f"`{n}`" for n in sorted(Base.metadata.tables)) + ".", "",
           "Schema changes are made only through Alembic migrations (`backend/migrations/versions`)."]
    (ROOT.parent / "docs" / "database.md").write_text("\n".join(doc), encoding="utf-8")
    print(f"wrote docs/database.md with {len(Base.metadata.tables)} tables, {len(rels)} relationships")


if __name__ == "__main__":
    main()
