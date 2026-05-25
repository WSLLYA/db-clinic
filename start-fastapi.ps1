$env:GRPC_ADDR = "localhost:50051"
$pythonPath = "C:\Users\$env:USERNAME\AppData\Local\Programs\Python\Python312\python.exe"
Set-Location "D:\code\db-clinic\python"
Write-Host "Starting Python FastAPI gateway on http://localhost:8001..." -ForegroundColor Green
& $pythonPath -m uvicorn server:app --host 0.0.0.0 --port 8001 --reload --reload-dir "D:\code\db-clinic\python"