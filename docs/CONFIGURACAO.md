# Configuração inicial

## Painel
Abra https://rtvcmrkbcjaihxhpaqqb.supabase.co/functions/v1/radar-dashboard.
No Supabase, em Authentication → URL Configuration, configure a mesma URL como Site URL e Redirect URL. Depois crie sua conta no painel.

## Telegram
1. Crie um bot pelo BotFather.
2. Envie uma mensagem ao bot e obtenha o chat ID pelo método oficial do Telegram.
3. Cadastre `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID` em Settings → Secrets and variables → Actions.

## E-mail opcional
Cadastre `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` e `EMAIL_TO`.
Para Gmail, use smtp.gmail.com, porta 465 e uma senha de app. Não use a senha normal da conta.

## Segurança e custos
- Nunca publique `SUPABASE_SECRET_KEY`, tokens ou senhas.
- O painel usa apenas a chave publicável do Supabase; a chave secreta fica no GitHub Actions.
- Não habilite upgrades ou cobrança automática.
- O repositório é público; os runners padrão do GitHub Actions são gratuitos para repositórios públicos, sujeitos aos limites e políticas do GitHub.
