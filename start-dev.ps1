Write-Host "=== Starting development services ===" -ForegroundColor Green

Start-Process powershell -ArgumentList "-ExecutionPolicy Bypass -File D:\code\db-clinic\start-grpc.ps1" -WorkingDirectory "D:\code\db-clinic"
Write-Host "Rust gRPC server starting... (waiting 10s)" -ForegroundColor Yellow

Start-Sleep -Seconds 10

Start-Process powershell -ArgumentList "-ExecutionPolicy Bypass -File D:\code\db-clinic\start-fastapi.ps1" -WorkingDirectory "D:\code\db-clinic"
Write-Host "Python FastAPI gateway starting... (waiting 3s)" -ForegroundColor Yellow

Start-Sleep -Seconds 3

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  gRPC server:   localhost:50051"
Write-Host "  Web UI:        http://localhost:8001"
Write-Host "  Settings:      http://localhost:8001/static/settings.html"
Write-Host "  Health:        http://localhost:8001/api/health"
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Services are running in separate windows." -ForegroundColor Green
Write-Host "Close those windows to stop the services." -ForegroundColor Yellow