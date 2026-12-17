import os
import json
import datetime
import requests

# Limpa espaços e quebras de linha invisíveis dos Secrets
SUPABASE_URL = os.environ["SUPABASE_URL"].strip().rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"].strip()

tabelas = ["incubacao", "vendas", "estoque", "caixa", "configuracoes", "usuarios"]
backup = {"data_backup": datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")}

headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}"
}

for t in tabelas:
    url = f"{SUPABASE_URL}/rest/v1/{t}?select=*"
    r = requests.get(url, headers=headers)
    if r.status_code == 200:
        backup[t] = r.json()
    else:
        backup[t] = []
        print(f"Aviso: falha ao ler {t} -> {r.status_code}")

os.makedirs("backups", exist_ok=True)
nome = f"backups/backup_jj_{datetime.date.today()}.json"
with open(nome, "w", encoding="utf-8") as f:
    json.dump(backup, f, ensure_ascii=False, indent=2)

print("Backup gerado em:", nome)
