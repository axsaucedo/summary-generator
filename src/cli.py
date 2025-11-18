import logging
from pathlib import Path
from typing import List, Optional
import typer
from rich.console import Console
from rich.progress import track

from .config import load_config, save_default_config
from .content_processor import ContentProcessor
from .output_formatter import OutputFormatter
from .models import URLInput, URLType

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = typer.Typer(
    name="llm-summary-generator",
    help="Generate newsletter content from URLs using LLM"
)
console = Console()


@app.command()
def process(
    urls: List[str] = typer.Argument(..., help="URLs to process in format [type:]url"),
    config_path: Optional[str] = typer.Option(None, "--config", "-c", help="Path to configuration file"),
    output_dir: Optional[str] = typer.Option(None, "--output-dir", "-o", help="Output directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging")
):
    """Process one or more URLs and generate newsletter content"""

    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        # Load configuration
        config = load_config(config_path)

        # Override output directory if provided
        if output_dir:
            config.output_directory = output_dir

        # Validate output directory
        formatter = OutputFormatter(config)
        if not formatter.validate_output_directory(config.output_directory):
            console.print(f"[red]Error: Cannot access output directory {config.output_directory}[/red]")
            raise typer.Exit(1)

        # Parse URLs
        url_inputs = []
        for url_string in urls:
            try:
                url_input = URLInput.parse_url_string(url_string, config.default_url_type)
                url_inputs.append(url_input)
                console.print(f"[green]Queued:[/green] {url_input.url_type.value}:{url_input.url}")
            except Exception as e:
                console.print(f"[red]Invalid URL format:[/red] {url_string} - {e}")
                continue

        if not url_inputs:
            console.print("[red]No valid URLs to process[/red]")
            raise typer.Exit(1)

        # Process URLs
        processor = ContentProcessor(config)
        console.print(f"\n[blue]Processing {len(url_inputs)} URLs...[/blue]")

        content_items = []
        for url_input in track(url_inputs, description="Processing URLs..."):
            content_item = processor.process_single_url(url_input)
            content_items.append(content_item)

            if content_item.error:
                console.print(f"[red]Failed:[/red] {content_item.url} - {content_item.error}")
            else:
                console.print(f"[green]Success:[/green] {content_item.url}")

        # Generate images
        console.print(f"\n[blue]Creating images...[/blue]")
        processor.generate_images(content_items, output_dir=config.output_directory)

        # Generate output
        console.print("\n[blue]Generating newsletter...[/blue]")
        result = formatter.generate_markdown_output(content_items, config.output_directory)

        # Print summary
        console.print(f"\n[bold green]Newsletter generated successfully![/bold green]")
        console.print(f"Output file: {result.output_file}")
        console.print(f"Processed: {result.success_count} successful, {result.error_count} failed")

        if result.error_count > 0:
            console.print(f"\n[yellow]Warning: {result.error_count} URLs failed to process[/yellow]")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        if verbose:
            raise
        raise typer.Exit(1)


@app.command()
def process_file(
    urls_file: str = typer.Argument(..., help="File containing URLs to process"),
    config_path: Optional[str] = typer.Option(None, "--config", "-c", help="Path to configuration file"),
    output_dir: Optional[str] = typer.Option(None, "--output-dir", "-o", help="Output directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging")
):
    """Process URLs from a file and generate newsletter content"""

    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        # Check if file exists
        if not Path(urls_file).exists():
            console.print(f"[red]Error: URLs file not found: {urls_file}[/red]")
            raise typer.Exit(1)

        # Load configuration
        config = load_config(config_path)

        # Override output directory if provided
        if output_dir:
            config.output_directory = output_dir

        # Validate output directory
        formatter = OutputFormatter(config)
        if not formatter.validate_output_directory(config.output_directory):
            console.print(f"[red]Error: Cannot access output directory {config.output_directory}[/red]")
            raise typer.Exit(1)

        # Parse URLs from file
        processor = ContentProcessor(config)
        url_inputs = processor.parse_urls_from_file(urls_file)

        if not url_inputs:
            console.print(f"[red]No valid URLs found in {urls_file}[/red]")
            raise typer.Exit(1)

        console.print(f"[green]Loaded {len(url_inputs)} URLs from {urls_file}[/green]")

        # Process URLs
        console.print(f"\n[blue]Processing URLs...[/blue]")
        content_items = []
        #for url_input in track(url_inputs, description="Processing URLs..."):
        #    content_item = processor.process_single_url(url_input)
        #    content_items.append(content_item)

        #    if content_item.error:
        #        console.print(f"[red]Failed:[/red] {content_item.url} - {content_item.error}")
        #    else:
        #        console.print(f"[green]Success:[/green] {content_item.url}")

        # Generate images
        console.print(f"\n[blue]Creating images...[/blue]")
        processor.generate_images(content_items, output_dir=config.output_directory)

        # Generate output
        console.print("\n[blue]Generating newsletter...[/blue]")
        result = formatter.generate_markdown_output(content_items, config.output_directory)

        # Print summary
        console.print(f"\n[bold green]Newsletter generated successfully![/bold green]")
        console.print(f"Output file: {result.output_file}")
        console.print(f"Processed: {result.success_count} successful, {result.error_count} failed")

        if result.error_count > 0:
            console.print(f"\n[yellow]Warning: {result.error_count} URLs failed to process[/yellow]")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        if verbose:
            raise
        raise typer.Exit(1)


@app.command()
def init_config(
    output_path: str = typer.Option("config.yaml", "--output", "-o", help="Output path for config file")
):
    """Generate a default configuration file"""
    try:
        save_default_config(output_path)
        console.print(f"[green]Default configuration saved to {output_path}[/green]")
    except Exception as e:
        console.print(f"[red]Error creating config file:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def create_urls_template(
    output_path: str = typer.Option("urls.txt", "--output", "-o", help="Output path for URLs template")
):
    """Create a template URLs file"""
    try:
        # Use default config to get formatter
        config = load_config()
        formatter = OutputFormatter(config)
        formatter.save_urls_template(output_path)
        console.print(f"[green]URLs template saved to {output_path}[/green]")
    except Exception as e:
        console.print(f"[red]Error creating URLs template:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def validate_config(
    config_path: str = typer.Option("config.yaml", "--config", "-c", help="Path to configuration file")
):
    """Validate a configuration file"""
    try:
        config = load_config(config_path)
        console.print(f"[green]Configuration file {config_path} is valid[/green]")
        console.print(f"Model: {config.model}")
        console.print(f"Output directory: {config.output_directory}")
        console.print(f"Default URL type: {config.default_url_type.value}")
    except Exception as e:
        console.print(f"[red]Configuration error:[/red] {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
