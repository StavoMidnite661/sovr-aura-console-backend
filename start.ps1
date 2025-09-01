# SOVR Empire Quick Launch
$host.ui.RawUI.WindowTitle = "SOVR Empire Command & Control"

# Cool ASCII art banner but keep it minimal
Write-Host @"

   ███████╗ ██████╗ ██╗   ██╗██████╗ 
   ██╔════╝██╔═══██╗██║   ██║██╔══██╗
   ███████╗██║   ██║██║   ██║██████╔╝
   ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗
   ███████║╚██████╔╝ ╚████╔╝ ██║  ██║
   ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝
                                     
"@ -ForegroundColor Cyan

Write-Host "🚀 Starting SOVR Empire..." -ForegroundColor Magenta

# Start dev server
npm run dev

# The script will exit when the server is stopped
Write-Host "`n👋 SOVR Empire shut down." -ForegroundColor Cyan
