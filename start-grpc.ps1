$env:PROTOC = "C:\Users\zhl\AppData\Local\Temp\opencode\protoc\bin\protoc.exe"
$env:Path = "C:\msys64\mingw64\bin;" + $env:Path
Set-Location "D:\code\db-clinic\rust"
Write-Host "Starting Rust gRPC server on localhost:50051..." -ForegroundColor Green
Start-Process -FilePath "$env:USERPROFILE\.cargo\bin\cargo.exe" -ArgumentList "run", "-p", "agent-grpc-server", "--", "--addr", "0.0.0.0:50051", "--skills-dir", "D:\code\db-clinic\skills" -WorkingDirectory "D:\code\db-clinic\rust"