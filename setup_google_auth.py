"""
Execute este script UMA VEZ no seu Mac para autenticar com o Google Drive.
Ele vai abrir o browser, você faz login, e gera o token para o Railway.

Como usar:
  python setup_google_auth.py

Pré-requisito: coloque credentials.json (tipo Desktop) dentro da pasta backend/
"""

import json
import os
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
CREDS_PATH = os.path.join(os.path.dirname(__file__), "backend", "credentials.json")
TOKEN_PATH = os.path.join(os.path.dirname(__file__), "backend", "token.json")

if not os.path.exists(CREDS_PATH):
    print("ERRO: backend/credentials.json não encontrado.")
    print("Baixe as credenciais Desktop do Google Cloud Console e salve lá.")
    exit(1)

print("Abrindo browser para autenticar com o Google...")
flow = InstalledAppFlow.from_client_secrets_file(CREDS_PATH, SCOPES)
creds = flow.run_local_server(port=8080)

# Save locally for local dev
with open(TOKEN_PATH, "w") as f:
    f.write(creds.to_json())

print(f"\nToken salvo em: {TOKEN_PATH}")
print("\n" + "=" * 60)
print("GOOGLE_TOKEN para o Railway (copie tudo abaixo):")
print("=" * 60)
print(creds.to_json())
print("=" * 60)
