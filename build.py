#!/usr/bin/env python3
"""
Fábrica de Apps — converte cada app HTML da pasta /apps em um PWA instalável
(iPhone/Safari e Android/Chrome) e gera um catálogo em /_site.

Formatos aceitos em /apps:
  apps/meu-app.html                 -> app de arquivo único
  apps/meu-app.png  (opcional)      -> ícone do app (quadrado, ideal 512x512)
  apps/meu-app/index.html           -> app em pasta (com css/js/imagens próprios)
  apps/meu-app/icone.png (opcional) -> ícone do app em pasta
"""
import hashlib
import html
import json
import re
import shutil
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
APPS = RAIZ / "apps"
SITE = RAIZ / "_site"

PALETA = ["#1E3A8A", "#0F766E", "#7C3AED", "#B91C1C", "#C2410C",
          "#0369A1", "#15803D", "#4338CA", "#9D174D", "#334155"]


def slugify(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t or "app"


def titulo_do_html(conteudo: str, padrao: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", conteudo, re.I | re.S)
    if m and m.group(1).strip():
        return html.unescape(re.sub(r"\s+", " ", m.group(1)).strip())
    return padrao.replace("-", " ").replace("_", " ").title()


def cor_do_app(slug: str) -> str:
    return PALETA[int(hashlib.md5(slug.encode()).hexdigest(), 16) % len(PALETA)]


def iniciais(nome: str) -> str:
    palavras = [p for p in re.split(r"\s+", nome) if p and p[0].isalnum()]
    if not palavras:
        return "A"
    if len(palavras) == 1:
        return palavras[0][:2].upper()
    return (palavras[0][0] + palavras[1][0]).upper()


def gerar_icone_base(nome: str, cor: str) -> Image.Image:
    tam = 1024
    img = Image.new("RGB", (tam, tam), cor)
    d = ImageDraw.Draw(img)
    txt = iniciais(nome)
    try:
        fonte = ImageFont.truetype("DejaVuSans-Bold.ttf", 420)
    except OSError:
        fonte = ImageFont.load_default(size=420)
    caixa = d.textbbox((0, 0), txt, font=fonte)
    w, h = caixa[2] - caixa[0], caixa[3] - caixa[1]
    d.text(((tam - w) / 2 - caixa[0], (tam - h) / 2 - caixa[1]), txt, fill="white", font=fonte)
    return img


def preparar_icones(destino: Path, icone_origem: Path | None, nome: str, cor: str):
    if icone_origem and icone_origem.exists():
        base = Image.open(icone_origem).convert("RGBA")
        fundo = Image.new("RGBA", base.size, cor)
        base = Image.alpha_composite(fundo, base).convert("RGB")
        lado = min(base.size)
        esq, topo = (base.width - lado) // 2, (base.height - lado) // 2
        base = base.crop((esq, topo, esq + lado, topo + lado))
    else:
        base = gerar_icone_base(nome, cor)

    for tam, arq in [(192, "icon-192.png"), (512, "icon-512.png"), (180, "apple-touch-icon.png")]:
        base.resize((tam, tam), Image.LANCZOS).save(destino / arq, optimize=True)

    # Ícone "maskable" (Android recorta em círculo): conteúdo com margem de segurança
    mask = Image.new("RGB", (512, 512), cor)
    miolo = base.resize((410, 410), Image.LANCZOS)
    mask.paste(miolo, (51, 51))
    mask.save(destino / "icon-maskable-512.png", optimize=True)


def manifest(nome: str, cor: str) -> dict:
    return {
        "name": nome,
        "short_name": nome[:12],
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "orientation": "any",
        "background_color": "#ffffff",
        "theme_color": cor,
        "lang": "pt-BR",
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }


SERVICE_WORKER = """// Gerado pela Fábrica de Apps — versão __VERSAO__
const CACHE = 'app-__VERSAO__';
const ESSENCIAIS = ['./', './index.html', './manifest.webmanifest',
  './icon-192.png', './icon-512.png', './apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ESSENCIAIS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// Rede primeiro (pega sempre a versão nova); sem internet, usa o cache.
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(
    fetch(e.request).then(resp => {
      if (resp && resp.ok && new URL(e.request.url).origin === location.origin) {
        const copia = resp.clone();
        caches.open(CACHE).then(c => c.put(e.request, copia));
      }
      return resp;
    }).catch(() => caches.match(e.request).then(r => r || caches.match('./index.html')))
  );
});
"""

REGISTRO_SW = """
<script>/* Fábrica de Apps */
if ('serviceWorker' in navigator) {
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('./sw.js').catch(function (e) { console.warn('SW:', e); });
  });
}
</script>
"""


def injetar_pwa(conteudo: str, nome: str, cor: str) -> str:
    nome_esc = html.escape(nome, quote=True)
    tags = []
    if not re.search(r'<meta[^>]+name=["\']viewport', conteudo, re.I):
        tags.append('<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">')
    if not re.search(r"<meta[^>]+charset", conteudo, re.I):
        tags.insert(0, '<meta charset="utf-8">')
    tags += [
        '<link rel="manifest" href="./manifest.webmanifest">',
        f'<meta name="theme-color" content="{cor}">',
        '<meta name="mobile-web-app-capable" content="yes">',
        '<meta name="apple-mobile-web-app-capable" content="yes">',
        '<meta name="apple-mobile-web-app-status-bar-style" content="default">',
        f'<meta name="apple-mobile-web-app-title" content="{nome_esc}">',
        '<link rel="apple-touch-icon" href="./apple-touch-icon.png">',
        '<link rel="icon" type="image/png" href="./icon-192.png">',
    ]
    bloco = "\n<!-- Fábrica de Apps: PWA -->\n" + "\n".join(tags) + "\n"

    # Remove manifest/apple-touch-icon antigos para não conflitar
    conteudo = re.sub(r'<link[^>]+rel=["\'](manifest|apple-touch-icon)["\'][^>]*>', "", conteudo, flags=re.I)

    if re.search(r"<head[^>]*>", conteudo, re.I):
        conteudo = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + bloco, conteudo, count=1, flags=re.I)
    elif re.search(r"<html[^>]*>", conteudo, re.I):
        conteudo = re.sub(r"(<html[^>]*>)", lambda m: m.group(1) + "<head>" + bloco + "</head>", conteudo, count=1, flags=re.I)
    else:  # fragmento HTML sem <html>/<head>
        conteudo = f"<!DOCTYPE html>\n<html lang=\"pt-BR\">\n<head>{bloco}<title>{nome_esc}</title>\n</head>\n<body>\n{conteudo}\n</body>\n</html>"

    if not re.match(r"\s*<!doctype", conteudo, re.I):
        conteudo = "<!DOCTYPE html>\n" + conteudo

    pos = conteudo.lower().rfind("</body>")
    return conteudo[:pos] + REGISTRO_SW + conteudo[pos:] if pos != -1 else conteudo + REGISTRO_SW


def construir_app(slug: str, html_origem: Path, pasta_origem: Path | None, icone: Path | None) -> dict:
    destino = SITE / slug
    if pasta_origem:
        shutil.copytree(pasta_origem, destino, dirs_exist_ok=True)
    else:
        destino.mkdir(parents=True, exist_ok=True)

    conteudo = html_origem.read_text(encoding="utf-8", errors="replace")
    nome = titulo_do_html(conteudo, slug)
    cor = cor_do_app(slug)

    (destino / "index.html").write_text(injetar_pwa(conteudo, nome, cor), encoding="utf-8")
    (destino / "manifest.webmanifest").write_text(json.dumps(manifest(nome, cor), ensure_ascii=False, indent=2), encoding="utf-8")
    versao = hashlib.sha1(conteudo.encode("utf-8", "replace")).hexdigest()[:10]
    (destino / "sw.js").write_text(SERVICE_WORKER.replace("__VERSAO__", versao), encoding="utf-8")
    preparar_icones(destino, icone, nome, cor)
    return {"slug": slug, "nome": nome, "cor": cor}


def catalogo(apps: list[dict]) -> str:
    agora = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    cards = "\n".join(
        f'<a class="card" href="./{a["slug"]}/"><img src="./{a["slug"]}/icon-192.png" alt="">'
        f'<span>{html.escape(a["nome"])}</span></a>' for a in apps
    ) or '<p class="vazio">Nenhum app ainda. Envie um arquivo .html para a pasta <b>apps</b>.</p>'
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meus Apps</title>
<style>
:root{{--bg:#f4f6fb;--tx:#0f172a;--card:#fff;--mut:#64748b;--br:#1E3A8A}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0b1220;--tx:#e2e8f0;--card:#162033;--mut:#94a3b8}}}}
*{{box-sizing:border-box}}body{{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--tx)}}
header{{background:var(--br);color:#fff;padding:28px 20px}}h1{{margin:0;font-size:1.6rem}}header p{{margin:6px 0 0;opacity:.85}}
main{{max-width:900px;margin:auto;padding:20px}}
.grade{{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:14px}}
.card{{background:var(--card);border-radius:18px;padding:18px 10px;text-align:center;text-decoration:none;color:var(--tx);box-shadow:0 2px 10px #0001}}
.card img{{width:72px;height:72px;border-radius:18px;display:block;margin:0 auto 10px}}
.card span{{font-size:.9rem;font-weight:600}}
.ajuda{{background:var(--card);border-radius:16px;padding:16px 20px;margin-top:24px;line-height:1.55}}
.ajuda h2{{font-size:1.05rem;margin:.2rem 0 .6rem}}.mut{{color:var(--mut);font-size:.8rem;margin-top:20px}}
</style></head><body>
<header><h1>📱 Meus Apps</h1><p>Toque em um app para abrir e depois instale na tela inicial.</p></header>
<main><div class="grade">{cards}</div>
<div class="ajuda"><h2>Como instalar</h2>
<b>iPhone/iPad (Safari):</b> abra o app → botão <b>Compartilhar</b> (quadrado com seta) → <b>Adicionar à Tela de Início</b>.<br>
<b>Android (Chrome):</b> abra o app → menu <b>⋮</b> → <b>Instalar app</b> (ou “Adicionar à tela inicial”).
</div><p class="mut">Atualizado em {agora}</p></main></body></html>"""


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)
    APPS.mkdir(exist_ok=True)

    gerados, usados = [], set()
    for item in sorted(APPS.iterdir()):
        if item.name.startswith("."):
            continue
        if item.is_file() and item.suffix.lower() in (".html", ".htm"):
            slug = slugify(item.stem)
            icone = next((p for p in (item.with_suffix(".png"), item.with_suffix(".jpg")) if p.exists()), None)
            args = (item, None, icone)
        elif item.is_dir() and (item / "index.html").exists():
            slug = slugify(item.name)
            icone = next((item / n for n in ("icone.png", "icon.png", "icone.jpg") if (item / n).exists()), None)
            args = (item / "index.html", item, icone)
        else:
            continue
        if slug in usados:
            print(f"⚠️  Ignorado (nome repetido): {item.name}")
            continue
        usados.add(slug)
        info = construir_app(slug, *args)
        gerados.append(info)
        print(f"✅ {info['nome']}  ->  /{slug}/")

    (SITE / "index.html").write_text(catalogo(gerados), encoding="utf-8")
    (SITE / ".nojekyll").write_text("")
    print(f"\n{len(gerados)} app(s) gerado(s) em {SITE}")


if __name__ == "__main__":
    main()
