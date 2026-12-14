# Radar Farmacêutico

Agente de monitoramento de concursos, seleções públicas, residências, bolsas e oportunidades profissionais para a área farmacêutica.

## Arquitetura gratuita

- **GitHub Actions:** execução agendada na nuvem (sem depender do computador do usuário).
- **Supabase Free:** PostgreSQL para oportunidades, histórico e compromissos.
- **Google News RSS:** descoberta inicial de notícias e publicações sem chave de API.
- **Telegram Bot API:** canal opcional de notificação no celular.
- **Painel web:** será adicionado em etapa posterior.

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

Notificação opcional pelo Telegram:

| Secret | Valor |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token criado no BotFather |
| `TELEGRAM_CHAT_ID` | ID do chat autorizado |

**Nunca** use a chave secreta no frontend, em commits, screenshots ou mensagens. Ela ignora RLS e deve existir somente como GitHub Actions Secret. O monitor envia essa chave no cabeçalho `apikey`, sem colocá-la no código.

## Execução

O workflow `.github/workflows/daily-monitor.yml` executa diariamente às 10:00 UTC (07:00 em Fortaleza, UTC−3), além de permitir execução manual.

Agendamentos do GitHub Actions podem atrasar em períodos de alta demanda; o cron não garante execução exatamente às 07:00.

## Estado atual

A primeira versão usa Google News RSS para descoberta, classifica por regras, remove duplicatas e grava candidatos no Supabase. É uma camada inicial automatizada, não um modelo generativo autônomo. Os registros devem ser conferidos no edital ou anúncio oficial.

O painel autenticado, o cadastro de candidaturas, os lembretes efetivos e o relatório por e-mail ainda precisam ser implementados e testados.
