# Rejoue tout le mini-projet de bout en bout (Windows PowerShell + Docker Desktop).
#   1. génère les données   2. démarre Neo4j   3. schéma + chargement
#   4. CRUD + requêtes      5. tests            6. export + analyses Hive
# Usage : powershell -ExecutionPolicy Bypass -File .\lancer_tout.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"

if (-not (Test-Path ".venv")) {
    python -m venv .venv
    .\.venv\Scripts\python -m pip install -q -r requirements.txt
}
$py = ".\.venv\Scripts\python.exe"

Write-Host "== 1. Génération des données ==" -ForegroundColor Cyan
& $py scripts\generer_donnees.py

Write-Host "== 2. Démarrage de Neo4j (base vierge) ==" -ForegroundColor Cyan
docker compose --profile bigdata down -v
docker compose up -d neo4j
do { Start-Sleep 3; $etat = docker inspect -f "{{.State.Health.Status}}" biblio_neo4j } while ($etat -ne "healthy")

Write-Host "== 3-4. Schéma, chargement, CRUD, requêtes ==" -ForegroundColor Cyan
& $py scripts\executer_cypher.py cypher\01_schema.cypher cypher\02_chargement.cypher `
      cypher\03_crud.cypher cypher\04_requetes.cypher --quiet

Write-Host "== 5. Tests ==" -ForegroundColor Cyan
& $py scripts\tests.py

Write-Host "== 6. Intégration Big Data : export Neo4j -> Hive ==" -ForegroundColor Cyan
& $py scripts\exporter_vers_hive.py
docker compose --profile bigdata up -d hive
do { Start-Sleep 5; docker exec biblio_hive beeline -u jdbc:hive2://localhost:10000 -e "show databases;" *> $null } while ($LASTEXITCODE -ne 0)
docker exec biblio_hive beeline -u jdbc:hive2://localhost:10000 --silent=true `
    --outputformat=table -f /scripts/analyse_bibliotheque.hql 2>$null |
    Out-File -Encoding utf8 resultats\06_hive_brut.txt

Write-Host "Terminé. Résultats dans le dossier resultats\  -  Neo4j Browser : http://localhost:7474" -ForegroundColor Green
