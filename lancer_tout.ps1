# Rejoue tout le mini-projet de bout en bout (Windows PowerShell + Docker Desktop).
#   1. génère les données   2. démarre Neo4j   3. schéma + chargement
#   4. CRUD + requêtes      5. tests            6. export + analyses Hive
#
# À lancer depuis le dossier du projet :
#   powershell -ExecutionPolicy Bypass -File .\lancer_tout.ps1
#
# Attention : la base Neo4j du projet est supprimée puis recréée à chaque lancement.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"
$py = ".\.venv\Scripts\python.exe"

function Stop-Projet([string]$message) {
    Write-Host "ERREUR : $message" -ForegroundColor Red
    exit 1
}

function Assert-Etape([string]$etape) {
    if ($LASTEXITCODE -ne 0) { Stop-Projet "l'étape « $etape » a échoué (voir le message ci-dessus)." }
}

Write-Host "== 0. Vérification des prérequis ==" -ForegroundColor Cyan
# cmd /c : sous PowerShell 5.1, rediriger la sortie d'erreur d'un programme arrête le script.
cmd /c "docker info >nul 2>&1"
if ($LASTEXITCODE -ne 0) { Stop-Projet "Docker ne répond pas. Démarrez Docker Desktop, attendez qu'il soit prêt, puis relancez." }
if (-not (Test-Path $py)) {
    cmd /c "python -c ""import sys; sys.exit(sys.version_info < (3, 12))"" >nul 2>&1"
    if ($LASTEXITCODE -ne 0) { Stop-Projet "Python 3.12 ou plus récent est requis (commande « python » introuvable ou trop ancienne)." }
    python -m venv .venv
    Assert-Etape "création de l'environnement Python"
}
& $py -m pip install -q --disable-pip-version-check -r requirements.txt
Assert-Etape "installation des dépendances Python"

Write-Host "== 1. Génération des données ==" -ForegroundColor Cyan
& $py scripts\generer_donnees.py
Assert-Etape "génération des données"

Write-Host "== 2. Démarrage de Neo4j (base vierge) ==" -ForegroundColor Cyan
docker compose --profile bigdata down -v
Assert-Etape "arrêt des anciens conteneurs"
docker compose up -d neo4j
Assert-Etape "démarrage de Neo4j"
$limite = (Get-Date).AddMinutes(5)
do {
    if ((Get-Date) -gt $limite) { Stop-Projet "Neo4j n'est pas prêt après 5 minutes (docker logs biblio_neo4j)." }
    Start-Sleep 3
    $etat = docker inspect -f "{{.State.Health.Status}}" biblio_neo4j
} while ($etat -ne "healthy")

Write-Host "== 3-4. Schéma, chargement, CRUD, requêtes ==" -ForegroundColor Cyan
& $py scripts\executer_cypher.py cypher\01_schema.cypher cypher\02_chargement.cypher `
      cypher\03_crud.cypher cypher\04_requetes.cypher --quiet
Assert-Etape "exécution des scripts Cypher"

Write-Host "== 5. Tests ==" -ForegroundColor Cyan
& $py scripts\tests.py
Assert-Etape "tests"

Write-Host "== 6. Intégration Big Data : export Neo4j -> Hive ==" -ForegroundColor Cyan
& $py scripts\exporter_vers_hive.py
Assert-Etape "export vers Hive"
docker compose --profile bigdata up -d hive
Assert-Etape "démarrage de Hive"
Write-Host "Attente de Hive (une à deux minutes)..."
$beeline = "docker exec biblio_hive beeline -u jdbc:hive2://localhost:10000"
$limite = (Get-Date).AddMinutes(8)
do {
    if ((Get-Date) -gt $limite) { Stop-Projet "Hive n'est pas prêt après 8 minutes (docker logs biblio_hive)." }
    Start-Sleep 5
    cmd /c "$beeline -e ""show databases;"" >nul 2>&1"
} while ($LASTEXITCODE -ne 0)
Write-Host "Analyses HiveQL en cours..."
cmd /c "$beeline --silent=true --outputformat=table -f /scripts/analyse_bibliotheque.hql 2>nul >resultats\06_hive_brut.txt"
Assert-Etape "analyses HiveQL"

Write-Host "Terminé. Résultats dans le dossier resultats\  -  Neo4j Browser : http://localhost:7474" -ForegroundColor Green
