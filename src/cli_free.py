"""
Google Maps Scrapper - FREE Version with AI Analysis.

NO API KEYS NEEDED for scraping!
AI Analysis supports multiple providers:
- Google Gemini (FREE) - https://aistudio.google.com/app/apikey  
- OpenAI GPT - https://platform.openai.com/api-keys

Usage:
    uv run python -m src.cli_free search "restaurantes" "Bogota, Colombia"
    uv run python -m src.cli_free analyze results.json
    uv run python -m src.cli_free models  # See available AI models
"""
import asyncio
import json
import csv
import os
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from dotenv import load_dotenv

from .services.playwright_scraper import GoogleMapsScraper
from .agents.gemini_analyzer import AIWebsiteAnalyzer, WebsiteAnalysis, AVAILABLE_MODELS, DEFAULT_MODELS

# Load environment variables
load_dotenv()

# Initialize
app = typer.Typer(
    name="gmaps-scrapper",
    help="🗺️ Google Maps Scrapper - FREE version with AI Analysis",
    add_completion=False
)
console = Console()

# Data directory for saving results
DATA_DIR = Path("data")
OUTPUT_DIR = Path("output")


def print_banner():
    """Print application banner."""
    banner = """
╔════════════════════════════════════════════════════════════════════╗
║         🗺️  Google Maps Business Scrapper - FREE VERSION  🗺️       ║
║                                                                    ║
║   ✅ NO API KEYS for scraping - Uses Playwright                    ║
║   ✅ FREE AI Analysis with Google Gemini                           ║
║   ✅ Search ANY location worldwide                                 ║
╚════════════════════════════════════════════════════════════════════╝
    """
    console.print(banner, style="bold green")


def ensure_dirs():
    """Ensure data directories exist."""
    DATA_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)


def save_results(data: Dict[str, Any], prefix: str = "search") -> Path:
    """Save results to JSON file and return the path."""
    ensure_dirs()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = DATA_DIR / f"{prefix}_{timestamp}.json"
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return filepath


def load_results(filepath: str) -> Dict[str, Any]:
    """Load results from JSON file."""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def export_to_csv(data: List[Dict], filepath: Path):
    """Export list of dicts to CSV."""
    if not data:
        return
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)


def export_to_excel(data: Dict[str, Any], filepath: Path):
    """Export to Excel with multiple sheets."""
    try:
        import pandas as pd
        
        with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
            # All businesses
            if data.get("businesses"):
                pd.DataFrame(data["businesses"]).to_excel(
                    writer, sheet_name="All Businesses", index=False
                )
            
            # Without website (leads)
            if data.get("businesses_without_website"):
                pd.DataFrame(data["businesses_without_website"]).to_excel(
                    writer, sheet_name="Leads - No Website", index=False
                )
            
            # With website
            if data.get("businesses_with_website"):
                pd.DataFrame(data["businesses_with_website"]).to_excel(
                    writer, sheet_name="With Website", index=False
                )
            
            # AI Analysis if present
            if data.get("ai_analyses"):
                pd.DataFrame(data["ai_analyses"]).to_excel(
                    writer, sheet_name="AI Analysis", index=False
                )
        
        return True
    except ImportError:
        console.print("[yellow]⚠️ pandas/openpyxl not installed, using CSV instead[/yellow]")
        return False


@app.command("search")
def search_businesses(
    query: str = typer.Argument(..., help="What to search (e.g., 'restaurants', 'dentistas')"),
    location: str = typer.Argument(..., help="Where to search (e.g., 'Bogota, Colombia')"),
    max_results: int = typer.Option(20, "--max", "-m", help="Max results to scrape"),
    headless: bool = typer.Option(True, "--headless/--visible", help="Hide or show browser"),
    analyze: bool = typer.Option(False, "--analyze", "-a", help="Run AI analysis on websites"),
    output_format: str = typer.Option("excel", "--format", "-f", help="Export: excel, csv, json")
):
    """
    🔍 Search for businesses on Google Maps.
    
    Examples:
        uv run python -m src.cli_free search "restaurantes" "Bogota, Colombia"
        uv run python -m src.cli_free search "dentists" "Paris, France" --max 30
        uv run python -m src.cli_free search "hotels" "Tokyo, Japan" --visible
        uv run python -m src.cli_free search "gyms" "Lima, Peru" --analyze
    """
    print_banner()
    ensure_dirs()
    
    console.print(f"\n[cyan]🔍 Searching: '{query}' in {location}[/cyan]")
    console.print(f"[dim]Max results: {max_results} | Headless: {headless}[/dim]\n")
    
    # Run scraper
    async def run_scraper():
        scraper = GoogleMapsScraper(headless=headless, slow_mo=50)
        try:
            await scraper.start()
            console.print("[green]✓ Browser started[/green]")
            result = await scraper.search_with_details(query, location, max_results)
            return result
        finally:
            await scraper.close()
            console.print("[green]✓ Browser closed[/green]")
    
    result = asyncio.run(run_scraper())
    
    # Save raw results
    result["search_query"] = query
    result["search_location"] = location
    result["scraped_at"] = datetime.now().isoformat()
    
    saved_path = save_results(result, "search")
    console.print(f"[dim]💾 Raw data saved to: {saved_path}[/dim]")
    
    # Display summary
    console.print("\n")
    console.print(Panel(
        f"""
[bold green]✓ Scraping Complete![/bold green]

📊 Total found: [bold]{result['total_found']}[/bold]
🚫 Without website: [bold yellow]{result['without_website']}[/bold yellow] ← [italic]Direct leads![/italic]
🌐 With website: [bold]{result['with_website']}[/bold]
        """,
        title="Results Summary",
        border_style="green"
    ))
    
    # Show businesses without website
    if result['businesses_without_website']:
        table = Table(title="🎯 TOP LEADS - Businesses WITHOUT Website")
        table.add_column("Name", style="cyan", no_wrap=True, max_width=30)
        table.add_column("Phone", style="green")
        table.add_column("Category", style="dim", max_width=20)
        
        for b in result['businesses_without_website'][:10]:
            table.add_row(
                b.get('name', 'N/A')[:30],
                b.get('phone') or "N/A",
                b.get('category') or "N/A"
            )
        
        console.print(table)
    
    # Run AI analysis if requested
    if analyze and result['businesses_with_website']:
        console.print("\n[cyan]🤖 Starting AI Analysis...[/cyan]")
        
        try:
            analyses = asyncio.run(run_ai_analysis(result['businesses_with_website']))
            result['ai_analyses'] = [a.to_dict() for a in analyses]
            
            # Re-save with analyses
            saved_path = save_results(result, "search_analyzed")
            
            # Show analysis results
            show_analysis_summary(analyses)
            
        except ValueError as e:
            console.print(f"[yellow]⚠️ AI Analysis skipped: {e}[/yellow]")
            console.print("[dim]Run 'analyze' command later with a Gemini API key[/dim]")
    
    # Export
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if output_format == "excel":
        filepath = OUTPUT_DIR / f"results_{timestamp}.xlsx"
        if not export_to_excel(result, filepath):
            filepath = OUTPUT_DIR / f"results_{timestamp}.csv"
            export_to_csv(result['businesses'], filepath)
    elif output_format == "csv":
        filepath = OUTPUT_DIR / f"results_{timestamp}.csv"
        export_to_csv(result['businesses'], filepath)
        
        # Also export leads separately
        if result['businesses_without_website']:
            leads_path = OUTPUT_DIR / f"leads_{timestamp}.csv"
            export_to_csv(result['businesses_without_website'], leads_path)
            console.print(f"[green]✓ Leads exported to: {leads_path}[/green]")
    else:
        filepath = OUTPUT_DIR / f"results_{timestamp}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    
    console.print(f"[green]✓ Results exported to: {filepath}[/green]")


@app.command("analyze")
def analyze_websites(
    input_file: str = typer.Argument(..., help="JSON file with search results"),
    max_analyze: int = typer.Option(10, "--max", "-m", help="Max websites to analyze"),
    provider: str = typer.Option(None, "--provider", "-p", help="AI provider: gemini or openai"),
    model: str = typer.Option(None, "--model", help="AI model (e.g., gemini-2.0-flash, gpt-4o-mini)")
):
    """
    🤖 Analyze websites with AI.
    
    Providers:
    - Gemini (FREE): https://aistudio.google.com/app/apikey
    - OpenAI: https://platform.openai.com/api-keys
    
    Examples:
        uv run python -m src.cli_free analyze data/search_20240101.json
        uv run python -m src.cli_free analyze data/search.json --provider gemini --model gemini-2.0-flash
        uv run python -m src.cli_free analyze data/search.json --provider openai --model gpt-4o-mini
    """
    print_banner()
    
    # Determine provider
    ai_provider = provider or os.getenv("AI_PROVIDER", "gemini").lower()
    
    # Check for API key
    if ai_provider == "gemini" and not (os.getenv("GOOGLE_GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        console.print("[red]❌ Gemini API key not found![/red]")
        console.print("\n[yellow]To get a FREE API key:[/yellow]")
        console.print("1. Go to: [cyan]https://aistudio.google.com/app/apikey[/cyan]")
        console.print("2. Click 'Create API Key'")
        console.print("3. Add to .env: GOOGLE_GEMINI_API_KEY=your_key")
        raise typer.Exit(1)
    elif ai_provider == "openai" and not os.getenv("OPENAI_API_KEY"):
        console.print("[red]❌ OpenAI API key not found![/red]")
        console.print("\n[yellow]To get an API key:[/yellow]")
        console.print("1. Go to: [cyan]https://platform.openai.com/api-keys[/cyan]")
        console.print("2. Create an API key")
        console.print("3. Add to .env: OPENAI_API_KEY=your_key")
        raise typer.Exit(1)
    
    # Load data
    console.print(f"\n[cyan]📂 Loading: {input_file}[/cyan]")
    data = load_results(input_file)
    
    businesses = data.get('businesses_with_website', [])
    if not businesses:
        console.print("[yellow]⚠️ No businesses with websites to analyze[/yellow]")
        raise typer.Exit(0)
    
    businesses = businesses[:max_analyze]
    ai_model = model or os.getenv("AI_MODEL") or DEFAULT_MODELS.get(ai_provider)
    console.print(f"[dim]Analyzing {len(businesses)} websites with {ai_provider}/{ai_model}...[/dim]\n")
    
    # Run analysis
    analyses = asyncio.run(run_ai_analysis(businesses, ai_provider, ai_model))
    
    # Show results
    show_analysis_summary(analyses)
    
    # Save results
    data['ai_analyses'] = [a.to_dict() for a in analyses]
    saved_path = save_results(data, "analyzed")
    console.print(f"\n[green]✓ Analysis saved to: {saved_path}[/green]")
    
    # Export
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = OUTPUT_DIR / f"analysis_{timestamp}.xlsx"
    export_to_excel(data, filepath)
    console.print(f"[green]✓ Exported to: {filepath}[/green]")


async def run_ai_analysis(
    businesses: List[Dict],
    provider: Optional[str] = None,
    model: Optional[str] = None
) -> List[WebsiteAnalysis]:
    """Run AI analysis on businesses with websites."""
    analyzer = AIWebsiteAnalyzer(provider=provider, model=model)
    console.print(f"[dim]Using: {analyzer.provider}/{analyzer.model}[/dim]")
    results = []
    
    try:
        for i, b in enumerate(businesses):
            name = b.get('name', 'Unknown')
            website = b.get('website')
            
            if not website:
                continue
            
            console.print(f"[{i+1}/{len(businesses)}] Analyzing: {name}...")
            
            try:
                result = await analyzer.analyze_website(name, website)
                results.append(result)
                
                # Quick status
                lead_icon = "🎯" if result.is_good_lead else "✓"
                color = "yellow" if result.is_good_lead else "green"
                console.print(
                    f"  └─ [{color}]Score: {result.overall_score}/100 | "
                    f"Lead: {result.lead_score}/100 {lead_icon}[/{color}]"
                )
                
            except Exception as e:
                console.print(f"  └─ [red]Error: {e}[/red]")
            
            await asyncio.sleep(1)  # Rate limiting
            
    finally:
        await analyzer.close()
    
    return results


def show_analysis_summary(analyses: List[WebsiteAnalysis]):
    """Display analysis summary."""
    if not analyses:
        return
    
    good_leads = [a for a in analyses if a.is_good_lead]
    
    console.print("\n")
    console.print(Panel(
        f"""
[bold green]✓ AI Analysis Complete![/bold green]

📊 Total analyzed: [bold]{len(analyses)}[/bold]
🎯 Good leads (score ≥60): [bold yellow]{len(good_leads)}[/bold yellow]
        """,
        title="Analysis Summary",
        border_style="green"
    ))
    
    if good_leads:
        table = Table(title="🎯 HOT LEADS - Websites Needing Improvement")
        table.add_column("Business", style="cyan", max_width=25)
        table.add_column("Score", justify="center")
        table.add_column("Lead", justify="center", style="yellow")
        table.add_column("Top Issue", style="dim", max_width=35)
        
        for a in sorted(good_leads, key=lambda x: x.lead_score, reverse=True)[:10]:
            top_issue = a.issues[0] if a.issues else "Review needed"
            if len(top_issue) > 35:
                top_issue = top_issue[:32] + "..."
            
            table.add_row(
                a.business_name[:25],
                f"{a.overall_score}/100",
                f"🎯 {a.lead_score}",
                top_issue
            )
        
        console.print(table)


@app.command("list-data")
def list_saved_data():
    """📂 List saved search results that can be analyzed."""
    print_banner()
    ensure_dirs()
    
    files = list(DATA_DIR.glob("*.json"))
    
    if not files:
        console.print("[yellow]No saved data files found.[/yellow]")
        console.print("[dim]Run a search first: python -m src.cli_free search ...[/dim]")
        return
    
    table = Table(title="📂 Saved Data Files")
    table.add_column("File", style="cyan")
    table.add_column("Date", style="dim")
    table.add_column("Businesses", justify="right")
    table.add_column("Analyzed", justify="center")
    
    for f in sorted(files, reverse=True):
        try:
            data = load_results(str(f))
            total = data.get('total_found', len(data.get('businesses', [])))
            has_analysis = "✓" if data.get('ai_analyses') else "❌"
            date = f.stem.split("_")[-2] if "_" in f.stem else "Unknown"
            
            table.add_row(f.name, date, str(total), has_analysis)
        except Exception:
            pass
    
    console.print(table)
    console.print("\n[dim]To analyze: python -m src.cli_free analyze data/<filename>.json[/dim]")


@app.command("models")
def list_models():
    """🤖 List available AI models and current configuration."""
    print_banner()
    
    current_provider = os.getenv("AI_PROVIDER", "gemini")
    current_model = os.getenv("AI_MODEL", DEFAULT_MODELS.get(current_provider, ""))
    
    # Current config
    console.print(Panel(
        f"""
[bold]Current Configuration:[/bold]

Provider: [cyan]{current_provider}[/cyan]
Model: [cyan]{current_model or 'default'}[/cyan]

[dim]Set in .env file or use --provider and --model flags[/dim]
        """,
        title="🤖 AI Configuration",
        border_style="blue"
    ))
    
    # Available models
    console.print("\n[bold]Available Models:[/bold]\n")
    
    for provider, models in AVAILABLE_MODELS.items():
        # Check if API key is configured
        if provider == "gemini":
            has_key = bool(os.getenv("GOOGLE_GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
            key_status = "✅" if has_key else "❌"
            key_info = "GOOGLE_GEMINI_API_KEY"
        else:
            has_key = bool(os.getenv("OPENAI_API_KEY"))
            key_status = "✅" if has_key else "❌"
            key_info = "OPENAI_API_KEY"
        
        table = Table(title=f"{provider.upper()} {key_status}", show_header=True)
        table.add_column("Model", style="cyan")
        table.add_column("Default", justify="center")
        table.add_column("Status")
        
        for model in models:
            is_default = "⭐" if model == DEFAULT_MODELS.get(provider) else ""
            status = "Ready" if has_key else f"Need {key_info}"
            table.add_row(model, is_default, status)
        
        console.print(table)
        console.print()
    
    # Instructions
    console.print("[bold]Get FREE API keys:[/bold]")
    console.print("  Gemini: [cyan]https://aistudio.google.com/app/apikey[/cyan]")
    console.print("  OpenAI: [cyan]https://platform.openai.com/api-keys[/cyan]")
    console.print("\n[bold]Usage:[/bold]")
    console.print("  [dim]uv run python -m src.cli_free analyze data.json --provider gemini --model gemini-2.0-flash[/dim]")
    console.print("\n[yellow]💡 TIP: You can use ANY model name, not just the ones listed above![/yellow]")
    console.print("[dim]   Example: --model gemini-3.0-flash-preview[/dim]")
    console.print("[dim]   New models will work as long as they exist in the provider's API.[/dim]")


@app.command("demo")
def demo():
    """🎬 Run a demo search with visible browser."""
    print_banner()
    console.print("\n[yellow]🎬 Running demo with VISIBLE browser...[/yellow]")
    console.print("[dim]Watch the browser scrape Google Maps in real-time![/dim]\n")
    
    search_businesses(
        query="restaurantes",
        location="Bogota, Colombia",
        max_results=5,
        headless=False,
        analyze=False,
        output_format="csv"
    )


@app.callback()
def main(version: bool = typer.Option(False, "--version", "-v")):
    """🗺️ Google Maps Scrapper - FREE with AI Analysis"""
    if version:
        console.print("Google Maps Scrapper v2.0.0 (Free Edition)")
        raise typer.Exit()


if __name__ == "__main__":
    app()
