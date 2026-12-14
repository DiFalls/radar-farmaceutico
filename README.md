# Radar Farmacêutico

Agente de monitoramento de concursos, seleções públicas, residências, bolsas e oportunidades profissionais para a área farmacêutica.

## Arquitetura gratuita

- **GitHub Actions:** execução agendada na nuvem (sem depender do computador do usuário).
- **Supabase Free:** PostgreSQL para oportunidades, histórico e compromissos.
- **Google News RSS:** descoberta inicial de notícias e publicações sem chave de API.
- **Telegram Bot API:** canal opcional de notificação no celular.
- **Painel web:** Supabase Edge Function (login por e-mail e senha), hospedada no próprio projeto.

> Não cadastrar cartão, não ativar serviços pagos e não habilitar upgrades automáticos. Planos gratuitos têm limites e podem mudar.

## Preferências do monitoramento

### Concursos e seleções públicas
Abrangência nacional. Priorizar editais que permitam realizar a prova no Ceará. Quando o local de prova não estiver confirmado, registrar a pendência sem afirmar que há prova no Ceará.

### Oportunidades profissionais
- Presenciais: Ceará.
- Híbridas e remotas: todo o Brasil.
- 12x36: remuneração mínima de R$ 2.000.
- Outras escalas: remuneração estritamente superior a R$ 2.000.
- Remuneração ou escala não informadas: manter para análise, sinalizando a informação ausente.
- Descartar apenas quando as informações disponíveis comprovarem que a vaga não atende aos limites.

### Categorias
Concursos públicos; seleções temporárias; residências; bolsas e pesquisa; indústria farmacêutica; farmácia clínica e hospitalar; docência; assuntos regulatórios; documentação técnica; trabalho remoto compatível.

## Configuração do GitHub Actions

Em **Settings → Secrets and variables → Actions → Repository secrets**, cadastre:

| Secret | Valor |
|---|---|
| `SUPABASE_URL` | URL do projeto Supabase |
| `SUPABASE_SECRET_KEY` | Chave secreta de servidor `sb_secret_...` |

Notificação no celular pelo Telegram:

| Secret | Valor |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token criado no BotFather |
| `TELEGRAM_CHAT_ID` | ID do chat autorizado |

Notificação por e-mail (opcional, via SMTP gratuito do seu provedor):

| Secret | Valor |
|---|---|
| `SMTP_HOST` | Ex.: `smtp.gmail.com` |
| `SMTP_PORT` | `465` (SSL) ou `587` (STARTTLS) |
| `SMTP_USERNAME` | Seu endereço de e-mail |
| `SMTP_PASSWORD` | Senha de aplicativo SMTP, nunca sua senha normal |
| `EMAIL_TO` | E-mail que receberá os relatórios |

**Nunca** use a chave secreta no frontend, em commits, screenshots ou mensagens. Ela ignora RLS e deve existir somente como GitHub Actions Secret. O monitor envia essa chave no cabeçalho `apikey`, sem colocá-la no código.

## Painel web

Acesse: https://rtvcmrkbcjaihxhpaqqb.supabase.co/functions/v1/radar-dashboard

1. No Supabase, abra **Authentication → URL Configuration**.
2. Defina a URL acima como Site URL e adicione-a também em Redirect URLs.
3. Abra o painel, crie sua conta e confirme o e-mail se a confirmação estiver habilitada.
4. O painel permite consultar oportunidades, registrar interesse, atualizar candidaturas e visualizar compromissos.

Ao acompanhar uma oportunidade, o painel cria um compromisso com o prazo oficial de inscrição, quando disponível. Se não houver prazo informado, cria um prazo pessoal de 7 dias, claramente identificado como não oficial.

## Execução

O workflow `.github/workflows/daily-monitor.yml` executa diariamente às 10:00 UTC (07:00 em Fortaleza, UTC−3), além de permitir execução manual.

Agendamentos do GitHub Actions podem atrasar em períodos de alta demanda; o cron não garante execução exatamente às 07:00.

## Estado atual

A primeira versão usa Google News RSS para descoberta, classifica por regras, remove duplicatas e grava candidatos no Supabase. É uma camada inicial automatizada, não um modelo generativo autônomo. Os registros devem ser conferidos no edital ou anúncio oficial.

O coletor e os lembretes automáticos estão implementados. As notificações só serão entregues depois que os respectivos secrets do Telegram e/ou SMTP forem configurados. O painel está publicado como Edge Function e requer configuração da URL de autenticação antes do primeiro cadastro.
