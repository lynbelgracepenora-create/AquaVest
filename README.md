# AquaHarvest — Fish Farm Management System
Oceanic Bento classroom application: Flask, HTML/CSS/JavaScript and Firebase Cloud Firestore.

## Local setup (PyCharm / Windows PowerShell)
Use Python 3.11 or 3.12. Open this folder in PyCharm and select a virtual environment.
Create a Firebase project and Cloud Firestore database. Publish `firestore.rules` in the console; the server Admin SDK uses IAM and bypasses client rules.
Download a service account key from Firebase Project settings > Service accounts. Save it locally as `ServiceAccountKey.json`.
```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python init_firestore.py
python seed_data.py --confirm
python app.py
```
Seeding is optional and requires an empty test database. Open http://127.0.0.1:5000 and /api/health.

## Features and data model
Fishponds -> fish_batches -> harvests, linked by document IDs. All three support list, search, single view, create, update and delete. Completed harvests reduce population; editing or deleting a harvest recalculates it. Revenue = weight × price. Referenced parent deletion is blocked. Capacity and mortality are validated transactionally. Scheduled harvests do not deduct population. The shared metadata lock is an internal transaction document, not a user collection. This small classroom implementation scans all records on writes; not intended for large production datasets.

## Vercel
Import the private repository. Add FIREBASE_SERVICE_ACCOUNT as the complete service account JSON and APP_PASSWORD as a strong unique password in Vercel environment variables. Redeploy. Browser HTTP Basic login: username admin, your configured password. Use HTTPS. Do not expose real farm data in this classroom app. Verify /api/health and CRUD after deployment.
Never commit .env or private keys. If a key was exposed, revoke it. Vercel configuration is supplied but live deployment has not been tested.

## Submission
Create a private GitHub repository, push source and README, invite kidlat14 as collaborator, and submit the repository link. Full timeliness credit requires submission and final push on or before December 6, 2026; due December 7.

## Verification checklist
Create pond, batch, and harvest; search and view each; edit harvest quantity and verify population; delete harvest and verify reversal; try overstocking, invalid dates and deleting referenced parents; test mobile layout and dark mode. Live Firestore verification requires your credentials.
