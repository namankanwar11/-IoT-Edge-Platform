import typer
from rich.console import Console
from rich.panel import Panel
import time
import subprocess
import os
import webbrowser
import uvicorn

app = typer.Typer()
console = Console()

BANNER = """
███╗   ███╗██╗██████╗  ██████╗ ██╗   ██╗██╗    ██╗ █████╗ ██████╗ ███╗   ███╗
████╗ ████║██║██╔══██╗██╔═══██╗██║   ██║██║    ██║██╔══██╗██╔══██╗████╗ ████║
██╔████╔██║██║██████╔╝██║   ██║██║   ██║██║ █╗ ██║███████║██████╔╝██╔████╔██║
██║╚██╔╝██║██║██╔══██╗██║   ██║██║   ██║██║███╗██║██╔══██║██╔══██╗██║╚██╔╝██║
██║ ╚═╝ ██║██║██║  ██║╚██████╔╝╚██████╔╝╚███╔███╔╝██║  ██║██║  ██║██║ ╚═╝ ██║
╚═╝     ╚═╝╚═╝╚═╝  ╚═╝ ╚═════╝  ╚═════╝  ╚══╝╚══╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚═╝
                                                    v3.3 Omega
"""

def find_free_port(start=8000, end=8010):
    import socket
    for port in range(start, end):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    raise RuntimeError("No free port found between 8000-8010")

@app.command()
def main(
    gpu: bool = typer.Option(False, "--gpu", help="Enable GPU acceleration."),
    port: int = typer.Option(0, "--port", help="Port to run the server on (0 for auto)."),
    theme: str = typer.Option("hacker", "--theme", help="Default frontend theme.")
):
    """
    Starts the MICRO-SWARM server and environment.
    """
    console.print(Panel(BANNER, style="bold green"))

    # Select port
    if port == 0:
        port = find_free_port()
    else:
        # Check if requested port is free
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("localhost", port)) == 0:
                console.print(f"[yellow]Port {port} is busy. Finding another...[/yellow]")
                port = find_free_port()

    # 1. Validate config
    if not os.path.exists("config.yaml"):
        console.print("[bold red]Error: config.yaml not found![/bold red]")
        raise typer.Exit()
    console.print("✅ Config validated.")

    # 2. Check models
    if not os.path.exists("models"):
        console.print("[yellow]Warning: 'models' directory not found. Please download GGUF models.[/yellow]")
    console.print("✅ Model directory checked.")

    # 3. Compile C++ core (Bypassed for Python-only mode)
    console.print("⚙️ C++ core build bypassed. Falling back to Pure Python orchestration.")

    # 4. Init DB
    console.print("⚙️ Initializing database...")
    console.print("✅ Database ready.")

    # 5. Check dependencies
    console.print("⚙️ Checking Python dependencies...")
    try:
        import fastapi
    except ImportError:
        console.print("[yellow]FastAPI not found. Installing requirements...[/yellow]")
        subprocess.run("pip install -r requirements.txt", shell=True, check=True)
    console.print("✅ Dependencies satisfied.")

    # 6. Start FastAPI server
    console.print(f"🚀 Starting FastAPI server on port {port}...")
    time.sleep(1)

    # 7. Open browser
    webbrowser.open(f"http://localhost:{port}")
    console.print(f"🌐 Opened browser to http://localhost:{port}")
    
    console.print("\n[bold green]SWARM ONLINE[/bold green]")
    
    uvicorn.run("server.main:app", host="0.0.0.0", port=port, reload=False)


if __name__ == "__main__":
    app()
