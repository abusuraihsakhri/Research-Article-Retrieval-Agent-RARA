import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .service import AgentService
from .database import Database
from .queue import ManualQueue
from .config import BROWSER_PROFILE_DIR

app = typer.Typer(add_completion=False, help="Scholarly Retrieval Agent")
console = Console()

@app.command("login-browser")
def login_browser():
    """Open the persistent browser profile for manual authentication."""
    async def run():
        from .browser import BrowserSession
        session = BrowserSession()
        await session.start(headless=False)
        page = await session.new_page()
        await page.goto("https://doi.org/", wait_until="domcontentloaded")
        console.print(
            "\n[bold]Authenticated browser session opened.[/bold]\n"
            "Log in manually to your institution/library/publisher.\n"
            "Complete MFA yourself if requested.\n"
            "Do not provide passwords to this program.\n"
            "Press Enter here when you are finished.\n"
        )
        await asyncio.to_thread(input)
        await session.close()
        console.print("[green]Browser session saved/closed.[/green]")
    asyncio.run(run())

@app.command("retrieve-doi")
def retrieve_doi(
    doi: str,
    dry_run: bool = typer.Option(False, "--dry-run")
):
    """Retrieve one DOI."""
    async def run():
        service = AgentService()
        try:
            result = await service.retrieve_doi(doi, dry_run=dry_run)
            console.print_json(data=result.to_dict())
        finally:
            await service.close()
    try:
        asyncio.run(run())
    except (ValueError, FileNotFoundError) as exc:
        raise typer.BadParameter(str(exc)) from exc

@app.command("retrieve-file")
def retrieve_file(
    path: Path,
    dry_run: bool = typer.Option(False, "--dry-run")
):
    """Retrieve all DOIs from TXT or CSV."""
    async def run():
        service = AgentService()
        try:
            results = await service.retrieve_file(path, dry_run=dry_run)
            success = sum(r.status == "success" for r in results)
            failed = sum(r.status == "failed" for r in results)
            console.print(
                f"\nCompleted: {len(results)} | "
                f"Success: {success} | Failed: {failed}"
            )
        finally:
            await service.close()
    try:
        asyncio.run(run())
    except (ValueError, FileNotFoundError) as exc:
        raise typer.BadParameter(str(exc)) from exc

@app.command()
def stats():
    """Show retrieval statistics."""
    db = Database()
    s = db.stats()
    table = Table(title="Retrieval Statistics")
    table.add_column("Metric")
    table.add_column("Count")
    for k, v in s.items():
        table.add_row(k, str(v))
    console.print(table)

@app.command()
def strategies(domain: str = typer.Option(None, "--domain")):
    """Show learned retrieval strategies."""
    db = Database()
    rows = db.strategy_rows(domain)
    table = Table(title="Learned Retrieval Strategies")
    for col in [
        "Domain", "Method", "Success", "Failure",
        "Last Success", "Last Failure"
    ]:
        table.add_column(col)
    for row in rows:
        table.add_row(*(str(x or "") for x in row))
    console.print(table)

@app.command("queue")
def queue():
    """Show pending manual-intervention tasks."""
    db = Database()
    tasks = ManualQueue(db).pending()
    if not tasks:
        console.print("[green]Manual queue is empty.[/green]")
        return

    table = Table(title="Manual Intervention Queue")
    for col in ["ID", "DOI", "Publisher", "Reason", "URL"]:
        table.add_column(col)
    for t in tasks:
        table.add_row(
            str(t["id"]),
            t["doi"],
            t["publisher"] or "",
            t["reason"][:80],
            t["url"] or ""
        )
    console.print(table)

@app.command("open-queue")
def open_queue():
    """
    Open pending manual tasks one by one in the authenticated browser.
    After completing the required legitimate action, press Enter to retry.
    """
    async def run():
        db = Database()
        q = ManualQueue(db)
        tasks = q.pending()

        if not tasks:
            console.print("[green]Manual queue is empty.[/green]")
            return

        from .browser import BrowserSession
        session = BrowserSession()
        await session.start(headless=False)

        try:
            for task in tasks:
                console.print(
                    f"\n[bold]Task {task['id']}[/bold]\n"
                    f"DOI: {task['doi']}\n"
                    f"Publisher: {task['publisher'] or ''}\n"
                    f"Reason: {task['reason']}\n"
                    f"URL: {task['url'] or ''}\n"
                )

                page = await session.new_page()
                if task["url"]:
                    try:
                        await page.goto(
                            task["url"],
                            wait_until="domcontentloaded",
                            timeout=60000
                        )
                    except Exception as exc:
                        console.print(f"[yellow]Navigation: {exc}[/yellow]")

                console.print(
                    "Complete any required legitimate login/manual action "
                    "in the browser, then press Enter to retry this DOI."
                )
                await asyncio.to_thread(input)

                service = AgentService(reuse_browser=False)
                service.browser_session = session
                service.retriever.browser_session = session

                try:
                    result = await service.retrieve_doi(task["doi"])
                    if result.status == "success":
                        q.resolve(task["id"], "resolved", "Retrieved successfully")
                        console.print("[green]Retrieved successfully.[/green]")
                    else:
                        console.print(
                            "[yellow]Still unsuccessful. Keeping task pending.[/yellow]"
                        )
                finally:
                    await service.close()
                await page.close()
        finally:
            await session.close()

    asyncio.run(run())

@app.command("resolve-task")
def resolve_task(
    task_id: int,
    status: str = typer.Option("resolved", "--status"),
    notes: str = typer.Option("", "--notes")
):
    """Manually mark a queue task as resolved/ignored."""
    if status not in {"resolved", "ignored", "pending"}:
        raise typer.BadParameter(
            "status must be resolved, ignored, or pending"
        )
    ManualQueue(Database()).resolve(task_id, status, notes)
    console.print(f"Task {task_id}: {status}")

if __name__ == "__main__":
    app()
