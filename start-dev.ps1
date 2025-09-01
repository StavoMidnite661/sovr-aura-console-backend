param(
    [switch]$NoBrowser
)

# Run the TypeScript file using ts-node
$noBrowserArg = if ($NoBrowser) { "--no-browser" } else { "" }
npx ts-node start-dev-server.ts $noBrowserArg
