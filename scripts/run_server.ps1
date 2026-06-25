$ErrorActionPreference = "Stop"
$port = if ($env:PORT) { $env:PORT } else { "8000" }
uvicorn src.server:app --host 0.0.0.0 --port $port

