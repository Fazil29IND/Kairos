# Local entry point for Windows. Keep per-run files separate from archived evidence.
param(
 [ValidateSet(
  "status","audit","test","verify","live","cohort","prepare","score","clear",
  "calibrate","compare","blend","probe","real-cohort","q7","injection","l5","l6","manifest",
  "receive","live-blend","trace","queue","calibration-pair","acceptance","acceptance-live","week-check","cards","ai-total",
  "web","web-dev","llm-check","score-llm"
 )]
 [string]$Action="status",
 [string]$InputPath,
 [string]$OutputPath,
 [string]$Ballots,
 [string]$SpecPath,
 [double]$Tolerance=-1,
 [Nullable[double]]$ModelGap,
 [ValidateSet("local","api","hybrid")][string]$LlmBackend="api",
 [ValidateSet("structured","embedding")][string]$LlmMethod="structured",
 [switch]$LiveMode
)
$ErrorActionPreference='Stop'
$homeDir=$PSScriptRoot
$keys=@("PYTHONPATH","PYTHONDONTWRITEBYTECODE","PYTHONUTF8","HF_HUB_OFFLINE","WS_MODELS","WS_QWEN","JUPYTER_RUNTIME_DIR","IPYTHONDIR","TEMP","TMP")
$saved=@{}
foreach($name in $keys){$saved[$name]=[Environment]::GetEnvironmentVariable($name,'Process')}
Push-Location -LiteralPath $homeDir
try{
 $runRoot=Join-Path $homeDir "runs"
 $null=New-Item -ItemType Directory -Path $runRoot -Force
 $runtimeDir=Join-Path $homeDir "runtime"
 $pyPaths=@((Join-Path $homeDir "src"),(Join-Path $homeDir "src\cli"))
 if(Test-Path -LiteralPath $runtimeDir){$pyPaths=@($runtimeDir)+$pyPaths}
 $env:PYTHONPATH=($pyPaths -join ";")
 $env:PYTHONDONTWRITEBYTECODE="1"
 $env:PYTHONUTF8="1"
 $env:HF_HUB_OFFLINE="1"
 $env:JUPYTER_RUNTIME_DIR=Join-Path $runRoot "jupyter"
 $env:IPYTHONDIR=Join-Path $runRoot "ipython"
 $env:TEMP=$runRoot
 $env:TMP=$runRoot
 $env:WS_QWEN=$null
 $env:WS_MODELS=Join-Path $homeDir "models"
 if(!$OutputPath){$OutputPath=Join-Path $runRoot ($Action+"-"+(Get-Date -Format "yyyyMMdd-HHmmss-fff"))}
 if($Action -in @("prepare","score","score-llm","clear","calibrate","compare","blend","real-cohort","q7","injection","l6","manifest","trace","queue","receive","live-blend","calibration-pair","acceptance","week-check","cards","ai-total") -and !$InputPath){
  throw "Set -InputPath as described in README.md and Kairos Explanation.md"
 }
 if($Action -in @("calibrate","compare","live-blend","calibration-pair") -and !$Ballots){
  throw "Set -Ballots to the ballot folder or the candidate report for comparison"
 }
 if($Action -in @("clear","l6","calibration-pair","receive") -and !$SpecPath){
  $needed=@{"clear"="clearance specification";"l6"="blind bundle";"calibration-pair"="candidate matrix";"receive"="ballot"}
  throw "Set -SpecPath to the $($needed[$Action]) JSON file"
 }
 switch($Action){
  "receive" {python src\cli\operations.py receive $InputPath $OutputPath --spec $SpecPath}
  "live-blend" {python src\cli\operations.py live-blend $InputPath $OutputPath --ballots $Ballots}
  "trace" {python src\cli\operations.py trace $InputPath $OutputPath}
  "cards" {python src\cli\operations.py cards $InputPath $OutputPath}
  "ai-total" {python src\cli\operations.py ai-total $InputPath $OutputPath}
  "queue" {
   if($null -eq $ModelGap){python src\cli\operations.py queue $InputPath $OutputPath}
   else {python src\cli\operations.py queue $InputPath $OutputPath --limit $ModelGap}
  }
  "calibration-pair" {python src\cli\operations.py calibration-pair $InputPath $OutputPath --spec $SpecPath --ballots $Ballots}
  "acceptance" {python src\cli\acceptance.py $OutputPath --existing $InputPath}
  "acceptance-live" {python src\cli\acceptance.py $OutputPath}
  "week-check" {python src\cli\operations.py week-check $InputPath $OutputPath --tolerance $Tolerance}
  "status"      {
   if(!(Test-Path -LiteralPath (Join-Path $homeDir "files.sha256"))){
    throw "Full local installation manifest (files.sha256) not found. On a GitHub clone, run 'python -B tools/check_repo.py' and '.\Kairos.ps1 test'."
   }
   python src\cli\check_install.py
  }
  "audit"       {
   if(!(Test-Path -LiteralPath (Join-Path $homeDir "runs\final-check\inventory.json"))){
    throw "Local delivery inventory (runs/final-check/inventory.json) not found. On a GitHub clone, run 'python -B tools/check_repo.py'."
   }
   python -B tools\final_check.py
  }
  "test"        {python -m unittest discover -s tests -v}
  "verify"      {$env:WS_MODELS=$null; python src\cli\run_notebook.py}
  "live"        {python src\cli\run_notebook.py}
  "cohort"      {python src\cli\validate_cohort.py $OutputPath}
  "prepare"     {python src\cli\prepare_submission.py $InputPath $OutputPath}
  "score"       {python src\cli\review_bundle.py $InputPath $OutputPath}
  "clear"       {python src\cli\clear_review.py $InputPath $SpecPath $OutputPath}
  "calibrate"   {python src\cli\panel.py calibrate $InputPath $Ballots $OutputPath}
  "compare"     {python src\cli\panel.py compare $InputPath $Ballots $OutputPath}
  "blend"       {python -m engine.event blend $InputPath $OutputPath}
  "probe"       {python src\cli\probe_original.py $OutputPath}
  "real-cohort" {python src\cli\run_cohort.py $InputPath $OutputPath}
  "q7"          {python src\cli\run_checks.py q7 $InputPath $OutputPath}
  "injection"   {
   if($LiveMode){python src\cli\run_checks.py injection $InputPath $OutputPath --live}
   else{python src\cli\run_checks.py injection $InputPath $OutputPath}
  }
  "l5"          {python src\cli\run_checks.py l5 $OutputPath}
  "l6"          {
   if($Tolerance -lt 0 -or $Tolerance -gt 4){throw "Set an explicit -Tolerance between 0 and 4 for L6"}
   python src\cli\run_checks.py l6 $InputPath $SpecPath $OutputPath --tolerance $Tolerance
  }
  "manifest"    {python src\cli\run_checks.py manifest $InputPath $OutputPath}
  "llm-check"   {python -m llm.cli check}
  "score-llm"   {python -m llm.cli score $InputPath --backend $LlmBackend --method $LlmMethod --output $OutputPath}
  "web"         {
   if(!(Test-Path -LiteralPath (Join-Path $homeDir "web\dist\index.html"))){
    if(!(Test-Path -LiteralPath (Join-Path $homeDir "web\node_modules"))){ npm --prefix web ci }
    npm --prefix web run build
   }
   cargo run --locked --bin server
  }
  "web-dev"     {
   if(!(Test-Path -LiteralPath (Join-Path $homeDir "web\node_modules"))){ npm --prefix web ci }
   Write-Host "Starting API server on http://127.0.0.1:3001. Run 'npm --prefix web run dev' in a second terminal for Vite HMR."
   cargo run --locked --bin server
  }
 }
 if($LASTEXITCODE -ne 0){throw "Kairos action did not complete. Review the message above."}
} finally {
 Pop-Location
 foreach($name in $keys){[Environment]::SetEnvironmentVariable($name,$saved[$name],'Process')}
}
