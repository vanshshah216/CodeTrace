# Asks for an AI key and keeps it in this terminal window only. It shows stars, and nothing is saved.
# Usage: & .\eval\key.ps1          for Groq
#        & .\eval\key.ps1 GEMINI_API_KEY
param([string]$Name = "GROQ_API_KEY")
$typed = Read-Host "Paste your key for $Name and press Enter" -AsSecureString
$key = [Net.NetworkCredential]::new("", $typed).Password.Trim()
if ($key.Length -lt 20) {
    Write-Host "That is too short for a key. Nothing was changed. Run the command again."
} else {
    Set-Item "env:$Name" $key
    Write-Host "Done. $Name is set until you close this window ($($key.Length) characters)."
}