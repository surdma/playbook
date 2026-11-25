"""AuraVibe unified Typer CLI (`auravibe`)."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import typer

from src.config import get_settings
from src.db.base import create_db_engine, create_session_factory, init_db
from src.domain.constants import LAGOS_TZ
from src.domain.exceptions import AuraVibeError, BatchValidationError
from src.repositories.batches import BatchRepository
from src.repositories.settings import SettingsRepository
from src.repositories.used_ids import UsedIdRepository
from src.services.enrichment import enrich_items
from src.services.ingestion import import_batch_file
from src.services.legacy_import import import_legacy_workspace
from src.services.scoring import score_candidate_row

app = typer.Typer(name="auravibe", help="AuraVibe organic X growth engine CLI.", no_args_is_help=True)
db_app = typer.Typer(help="SQLite database lifecycle and migration commands.")
batch_app = typer.Typer(help="Import, inspect, and export scouting batches.")
settings_app = typer.Typer(help="Read and update runtime app settings.")

app.add_typer(db_app, name="db")
app.add_typer(batch_app, name="batch")
app.add_typer(settings_app, name="settings")


def _session_factory():
    cfg = get_settings()
    engine = create_db_engine(settings=cfg)
    init_db(engine)
    return create_session_factory(engine), cfg


@db_app.command("init")
def db_init() -> None:
    """Create data directories and initialize SQLite schema."""
    cfg = get_settings()
    cfg.ensure_data_dirs()
    engine = create_db_engine(settings=cfg)
    init_db(engine)
    typer.echo(f"Initialized database at {cfg.db_path}")


@db_app.command("migrate")
def db_migrate() -> None:
    """Run Alembic migrations to head."""
    from alembic.config import Config

    from alembic import command

    cfg = get_settings()
    cfg.ensure_data_dirs()
    alembic_ini = Path(__file__).resolve().parents[2] / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option("script_location", str(alembic_ini.parent / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", cfg.db_url)
    command.upgrade(alembic_cfg, "head")
    typer.echo(f"Migrated {cfg.db_path} to head")


@db_app.command("backup")
def db_backup() -> None:
    """Copy the current SQLite database into data/backups/."""
    cfg = get_settings()
    cfg.ensure_data_dirs()
    if not cfg.db_path.exists():
        typer.secho(f"Database does not exist yet: {cfg.db_path}", fg=typer.colors.YELLOW)
        raise typer.Exit(code=1)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = cfg.backups_dir / f"auravibe_{ts}.db"
    shutil.copy2(cfg.db_path, dest)
    typer.echo(f"Backed up database to {dest}")


@db_app.command("import-legacy")
def db_import_legacy(
    archive: bool = typer.Option(False, "--archive", help="Copy legacy files to data/archive/legacy/"),
) -> None:
    """Import legacy auravibe/*.json, caches, used_ids.txt, and config into SQLite."""
    session_factory, cfg = _session_factory()
    with session_factory() as session:
        summary = import_legacy_workspace(session, settings=cfg, archive_files=archive)
    typer.echo(json.dumps(summary, indent=2))


@batch_app.command("import")
def batch_import(
    draft_file: Path = typer.Argument(..., exists=True, readable=True, help="Draft JSON file path"),
    report: Path | None = typer.Option(None, "--report", help="Optional Markdown report path"),
    no_archive: bool = typer.Option(False, "--no-archive", help="Keep draft file in place instead of archiving"),
    keep_old: bool = typer.Option(False, "--keep-old", help="Keep previous batches instead of purging them"),
) -> None:
    """Validate and import a drafted batch JSON into SQLite (purges older batches by default)."""
    session_factory, cfg = _session_factory()
    try:
        with session_factory() as session:
            batch, created = import_batch_file(
                session,
                draft_file,
                report_path=report,
                archive=not no_archive,
                purge_old=not keep_old,
                settings=cfg,
            )
            verb = "Imported" if created else "Updated"
            typer.echo(f"{verb} batch #{batch.id} ({batch.date} / {batch.slot}) status={batch.status}")
    except BatchValidationError as exc:
        typer.secho("Batch validation failed:", fg=typer.colors.RED, err=True)
        for err in exc.errors:
            typer.secho(f"  - {err.path}: {err.message}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from exc
    except AuraVibeError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


@batch_app.command("list")
def batch_list() -> None:
    """List active imported batches (auto-purges queues older than 1 hour)."""
    from src.services.pull import purge_stale_batches

    session_factory, cfg = _session_factory()
    with session_factory() as session:
        purge_stale_batches(session, settings=cfg)
        batches = BatchRepository(session).list_all()
        if not batches:
            typer.echo("No active batches (queues expire after 1 hour).")
            return
        for b in batches:
            q_cnt = len([i for i in b.items if not i.kind.startswith("spare_")])
            typer.echo(f"#{b.id:<3} {b.date}  {b.slot:<12} status={b.status:<12} items={q_cnt} likes={len(b.likes)}")


@app.command("pull")
def pull_cmd(
    source: str = typer.Option("cdp", "--source", help="Collector source: cdp | api | playwright"),
    max_items: int = typer.Option(8, "--max-items", min=1, max=20, help="Max primary queue items"),
    weekend: bool = typer.Option(False, "--weekend", help="Use weekend 60m tweet age cap"),
) -> None:
    """Crawl fresh X candidates, purge old queues, score/draft, and persist a new 1-hour queue."""
    from src.services.pull import pull_live_queue

    session_factory, cfg = _session_factory()
    try:
        with session_factory() as session:
            res = pull_live_queue(
                session,
                source=source,
                max_items=max_items,
                weekend=weekend,
                settings=cfg,
            )
            batch = res.pop("batch")
            out = {"batch_id": batch.id, "date": batch.date, "slot": batch.slot, **res}
        typer.echo(json.dumps(out, indent=2))
    except AuraVibeError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


@batch_app.command("show")
def batch_show(batch_id: int = typer.Argument(..., help="Batch ID")) -> None:
    """Display enriched items and derived growth scores for a batch."""
    session_factory, cfg = _session_factory()
    with session_factory() as session:
        batch = BatchRepository(session).get(batch_id)
        if batch is None:
            typer.secho(f"Batch #{batch_id} not found", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1)
        queue_items = [i for i in batch.items if not i.kind.startswith("spare_")]
        enriched = enrich_items(session, queue_items, settings=cfg)
        for item in sorted(enriched, key=lambda x: (x.growth.score if x.growth else -1), reverse=True):
            g = item.growth
            g_str = f"{g.score:>3} ({g.grade})" if g else "  — (Original)"
            typer.echo(f"#{item.n:<2} [{item.item_status:<7}] @{item.author_handle:<18} growth={g_str}")


@batch_app.command("export")
def batch_export(
    batch_id: int = typer.Argument(..., help="Batch ID"),
    out: Path | None = typer.Option(None, "--out", help="Write markdown report to file"),
) -> None:
    """Export a batch's Markdown report (stored or synthesized from SQLite)."""
    from src.services.reporting import get_or_generate_batch_report

    session_factory, cfg = _session_factory()
    try:
        with session_factory() as session:
            md, _generated = get_or_generate_batch_report(session, batch_id, settings=cfg)
        if out is not None:
            out.write_text(md, encoding="utf-8")
            typer.echo(f"Wrote report for batch #{batch_id} to {out}")
        else:
            typer.echo(md)
    except AuraVibeError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


@app.command("serve")
def serve(
    host: str | None = typer.Option(None, "--host", help="Bind host (default from config)"),
    port: int | None = typer.Option(None, "--port", help="Bind port (default from config)"),
    reload: bool = typer.Option(False, "--reload", help="Auto-reload on code changes"),
) -> None:
    """Run the AuraVibe FastAPI server (/api/v1 and /app)."""
    import uvicorn

    cfg = get_settings()
    uvicorn.run(
        "src.api.app:create_app",
        factory=True,
        host=host or cfg.host,
        port=port or cfg.port,
        reload=reload,
    )


@app.command("sync")
def sync_cmd(
    batch_id: int = typer.Argument(..., help="Batch ID to refresh"),
    verify: bool = typer.Option(False, "--verify", help="Also verify sent replies via attached Chrome CDP"),
) -> None:
    """Refresh live X metrics into metric_snapshots and optionally verify replies on X."""
    from src.services.live_sync import sync_batch_metrics, verify_batch_on_x_cdp

    session_factory, cfg = _session_factory()
    try:
        with session_factory() as session:
            sync_res = sync_batch_metrics(session, batch_id, settings=cfg, force=True)
            out: dict[str, Any] = {"sync": sync_res}
            if verify:
                out["verify"] = verify_batch_on_x_cdp(session, batch_id, settings=cfg)
        typer.echo(json.dumps(out, indent=2))
    except AuraVibeError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


@app.command("execute")
def execute_cmd(
    tap_link: str = typer.Argument(..., help="Prefilled https://x.com/ intent URL"),
    same_tab: bool = typer.Option(False, "--same-tab", help="Open in current tab instead of new tab"),
) -> None:
    """Explicitly open a prefilled X intent link in @surdma's attached Chrome session."""
    from src.services.execution import open_intent_in_chrome

    session_factory, cfg = _session_factory()
    try:
        with session_factory() as session:
            res = open_intent_in_chrome(
                session, tap_link=tap_link, open_in_new_tab=not same_tab, settings=cfg
            )
        typer.echo(json.dumps(res, indent=2))
    except AuraVibeError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


@app.command("collect")
def collect_cmd(
    source: str = typer.Option("cdp", "--source", help="Collector source: cdp | api | playwright"),
    out: Path = typer.Option(Path("candidates.json"), "--out", help="Output JSON path"),
) -> None:
    """Scout fresh candidate tweets from CDP, X API v2, or Playwright."""
    from src.collectors.api import collect_api_candidates
    from src.collectors.cdp import collect_cdp_candidates
    from src.collectors.playwright import collect_playwright_candidates

    cfg = get_settings()
    try:
        if source == "cdp":
            data = collect_cdp_candidates(settings=cfg)
        elif source == "api":
            data = collect_api_candidates()
        elif source == "playwright":
            data = collect_playwright_candidates()
        else:
            typer.secho(f"Unknown source: {source} (use cdp, api, or playwright)", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2)
        out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        typer.echo(f"Collected {len(data.get('candidates', []))} candidates via {source} -> {out}")
    except AuraVibeError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


@app.command("score")
def score_candidates(
    candidates: Path = typer.Argument(..., exists=True, readable=True),
    weekend: bool = typer.Option(False, "--weekend"),
    allow_crossover: bool = typer.Option(False, "--allow-crossover"),
    min_followers: int = typer.Option(800, "--min-followers"),
    out: Path = typer.Option(Path("scored.json"), "--out"),
) -> None:
    """Filter and score raw scouted candidates using the unified growth engine."""
    session_factory, _ = _session_factory()
    with session_factory() as session:
        used = UsedIdRepository(session).list_all()
    blob = json.loads(candidates.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    for row in blob.get("candidates") or []:
        ok, reason, sc, row2 = score_candidate_row(
            row,
            now=now,
            used_ids=used,
            weekend=weekend,
            allow_crossover=allow_crossover,
            min_followers=min_followers,
        )
        row2["score"] = sc
        row2["filter_reason"] = reason
        (kept if ok else dropped).append(row2)
    kept.sort(key=lambda r: r["score"], reverse=True)
    out.write_text(
        json.dumps(
            {"scored_at": datetime.now(LAGOS_TZ).isoformat(), "kept": kept, "dropped": dropped},
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    typer.echo(f"kept {len(kept)}, dropped {len(dropped)} -> {out}")


@settings_app.command("get")
def settings_get() -> None:
    """Print current runtime settings as JSON."""
    session_factory, cfg = _session_factory()
    with session_factory() as session:
        data = SettingsRepository(session, cfg).get_all()
    typer.echo(json.dumps(data, indent=2))


@settings_app.command("set")
def settings_set(key: str = typer.Argument(...), value_json: str = typer.Argument(...)) -> None:
    """Set a runtime setting key using a JSON-encoded value (e.g. true, 12, '\"on-demand\"')."""
    session_factory, cfg = _session_factory()
    try:
        parsed = json.loads(value_json)
    except json.JSONDecodeError:
        parsed = value_json
    with session_factory() as session:
        updated = SettingsRepository(session, cfg).set_key(key, parsed)
        session.commit()
    typer.echo(json.dumps(updated, indent=2))
