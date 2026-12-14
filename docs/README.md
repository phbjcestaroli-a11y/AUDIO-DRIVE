# Audio Drive

Grave uma nota de voz no navegador ou selecione um arquivo de áudio. Revise a transcrição e o nome sugerido antes de salvar o texto no Google Drive.

## Fluxo da aplicação

1. A interface em `front/` envia o áudio para `POST /transcribe`. A API FastAPI em `back/main.py` usa Whisper e remove o arquivo temporário ao encerrar a requisição.
2. O usuário edita o texto e o nome do arquivo. As primeiras dez palavras formam a sugestão inicial.
3. `POST /save` grava um arquivo UTF-8 com extensão `.txt` e devolve o link do Drive.

## Execução local

Na raiz, com um ambiente virtual Python 3 ativo, instale as dependências e copie o modelo de configuração.

```bash
python -m pip install -r requirements.txt
cp .env.example .env
```

Preencha `OPENAI_API_KEY` no arquivo `.env`. Para salvar na raiz do Drive, deixe `DRIVE_FOLDER_ID` vazio. Para usar uma pasta específica, informe o ID de uma pasta acessível à aplicação.

Ative a API do Google Drive e salve as credenciais OAuth de aplicativo para computador em `back/credentials.json`. O primeiro comando abaixo abre a autorização no navegador e grava `back/token.json`.

```bash
python back/setup_google_auth.py
python -m uvicorn back.main:app --env-file .env --reload
```

Abra [a interface](http://localhost:8000) e confira [a saúde da API](http://localhost:8000/health). A verificação de saúde funciona sem chamar os provedores.

## Publicação

O Procfile inicia a API e a interface juntas. Para hospedar a parte estática separadamente, publique `front/` e ajuste o destino em `front/_redirects`. No servidor, `GOOGLE_TOKEN` aceita o JSON de autorização como segredo. Restrinja o acesso ao serviço antes de expor uma conta do Drive ou uma chave paga.
