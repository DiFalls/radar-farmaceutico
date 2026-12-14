import os, json, hashlib, re, html
from datetime import datetime, timezone
from urllib.parse import quote_plus
import feedparser, requests

SUPABASE_URL=os.environ["SUPABASE_URL"].rstrip("/")
KEY=os.environ["SUPABASE_SERVICE_ROLE_KEY"]
HEAD={"apikey":KEY,"Authorization":f"Bearer {KEY}","Content-Type":"application/json","Prefer":"resolution=merge-duplicates,return=minimal"}
QUERIES=json.load(open("config/search_queries.json",encoding="utf-8"))["queries"]
TERMS=["farmac","farmácia","farmaceut","residência","concurso","edital","bolsa","pesquisa","assuntos regulatórios","qualidade","hospital","docência"]
def classify(text):
 t=text.lower()
 if any(x in t for x in ["concurso","edital","concurso público"]): return "public_exam"
 if "residência" in t: return "residency"
 if any(x in t for x in ["bolsa","pesquisa","pesquisador","capes","cnpq","fiocruz"]): return "research_scholarship"
 if any(x in t for x in ["professor","docência","docente"]): return "teaching"
 if any(x in t for x in ["regulatório","indústria","garantia da qualidade","controle de qualidade","p&d"]): return "pharma_industry"
 if any(x in t for x in ["hospital","clínica","assistência farmacêutica"]): return "clinical_pharmacy"
 if any(x in t for x in ["seleção temporária","processo seletivo","temporário"]): return "temporary_public_selection"
 if any(x in t for x in ["remoto","híbrido","home office"]): return "remote_work"
 return "other"
def clean(s):
 return re.sub(r"\s+"," ",html.unescape(re.sub("<[^>]+>"," ",s or ""))).strip()
def score(title,summary,link):
 t=(title+" "+summary).lower()
 points=25
 points+=20 if any(x in t for x in ["farmacêutico","farmacêutica","farmácia"]) else 5
 points+=15 if any(x in t for x in ["inscrição","inscrições","edital","processo seletivo","contrata","vaga"]) else 4
 points+=10 if link.startswith("https://") else 0
 points+=10 if any(x in t for x in ["ceará","fortaleza","remoto","híbrido","nacional"]) else 3
 points+=10 if any(x in t for x in ["salário","bolsa","remuneração","r$"]) else 2
 return min(points,100)
seen=set(); records=[]
for q in QUERIES:
 url="https://news.google.com/rss/search?q="+quote_plus(q["query"])+"&hl=pt-BR&gl=BR&ceid=BR:pt-419"
 try:
  feed=feedparser.parse(url)
  for e in feed.entries[:20]:
   title=clean(e.get("title","")); link=e.get("link",""); summary=clean(e.get("summary",""))
   text=(title+" "+summary).lower()
   if not title or not link or not any(k in text for k in TERMS): continue
   fp=hashlib.sha256(link.split("?")[0].encode()).hexdigest()
   if fp in seen: continue
   seen.add(fp)
   records.append({"title":title[:500],"description":summary[:4000],"category":classify(text),"source_url":link,"status":"under_review","reliability":"preliminary","opportunity_score":score(title,summary,link),"score_breakdown":{"method":"heuristic_v1","search_query":q["name"]},"fingerprint":fp,"last_checked_at":datetime.now(timezone.utc).isoformat()})
 except Exception as ex: print("feed_error",q["name"],str(ex)[:200])
new=0
for item in records:
 r=requests.post(SUPABASE_URL+"/rest/v1/opportunities?on_conflict=fingerprint",headers=HEAD,json=item,timeout=25)
 if r.status_code not in (200,201,204): print("db_error",r.status_code,r.text[:300])
 else: new+=1
print(f"Feeds checked: {len(QUERIES)}; unique candidates processed: {len(records)}; upserts: {new}")
token=os.getenv("TELEGRAM_BOT_TOKEN"); chat=os.getenv("TELEGRAM_CHAT_ID")
if token and chat and records:
 msg="💊 Radar Farmacêutico\n"+str(len(records))+" novos/atualizados candidatos encontrados. Consulte o banco/painel e confirme cada edital na fonte oficial."
 requests.post(f"https://api.telegram.org/bot{token}/sendMessage",json={"chat_id":chat,"text":msg},timeout=20)
