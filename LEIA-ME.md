# 📱 Fábrica de Apps — HTML → app no iPhone e no Android

Você envia um arquivo `.html` para a pasta **apps** e, em 1–2 minutos, ele aparece publicado
como app instalável, com ícone, tela cheia e funcionamento offline.

Endereço final dos seus apps:  `https://SEU-USUARIO.github.io/meus-apps/`

---

## PARTE 1 — Configuração (fazer UMA vez só, ~10 min, tudo pelo navegador)

1. Crie uma conta em **github.com** (se ainda não tiver).
2. Clique em **+** (canto superior direito) → **New repository**.
   - Nome: `meus-apps`
   - Marque **Public** *(GitHub Pages gratuito exige repositório público)*
   - Clique em **Create repository**.
3. Na página do repositório vazio, clique no link **uploading an existing file**.
4. Descompacte o ZIP no computador e **arraste o CONTEÚDO da pasta `fabrica-de-apps`**
   (as pastas `.github`, `apps`, `tools` e este arquivo) para a área de upload.
   - ⚠️ A pasta `.github` começa com ponto e pode ficar oculta no Windows/Mac.
     No Windows: Explorer → *Exibir* → *Itens ocultos*. No Mac: `Cmd + Shift + .`
   - Se o upload não aceitar a pasta `.github`, veja a seção **"Plano B"** abaixo.
   - Clique em **Commit changes**.
5. Vá em **Settings** → **Pages** (menu lateral) → em *Source*, escolha **GitHub Actions**.
6. Vá na aba **Actions** → clique em **Publicar apps** → **Run workflow** → **Run workflow**.
7. Quando ficar verde ✅, abra `https://SEU-USUARIO.github.io/meus-apps/`.
   Você verá o catálogo com o app de exemplo.

## PARTE 2 — Publicar um app novo (sempre que quiser)

1. Abra o repositório `meus-apps` → entre na pasta **apps**.
2. **Add file** → **Upload files** → arraste seu `meu-app.html` → **Commit changes**.
3. Aguarde 1–2 minutos (aba **Actions** mostra o andamento).
4. Pronto: `https://SEU-USUARIO.github.io/meus-apps/meu-app/`

**Atualizar um app:** envie o arquivo novamente com o mesmo nome (substitui).
**Remover um app:** abra o arquivo na pasta `apps` → ⋯ → **Delete file**.

### Dicas
- O **nome do app** vem do `<title>` do HTML. Sem `<title>`, usa o nome do arquivo.
- **Ícone próprio:** envie junto uma imagem PNG quadrada com o mesmo nome
  (`meu-app.html` + `meu-app.png`). Sem ela, é gerado um ícone com as iniciais.
- **App com vários arquivos** (css, js, imagens): crie uma pasta `apps/meu-app/`
  com um `index.html` dentro (e opcionalmente `icone.png`).
- Use nomes sem espaços e acentos (ex.: `vade-mecum.html`). Se usar, o sistema converte.

## PARTE 3 — Instalar no celular

**iPhone / iPad** — precisa ser pelo **Safari**:
abra o link → botão **Compartilhar** (quadrado com seta ↑) → **Adicionar à Tela de Início** → **Adicionar**.
O app abre em tela cheia, sem barra do navegador.

**Android** — pelo **Chrome**:
abra o link → menu **⋮** → **Instalar app** (ou *Adicionar à tela inicial*).

---

## Opcional — gerar APK Android (arquivo instalável)

Aba **Actions** → **Gerar APK Android (opcional)** → **Run workflow** → digite o nome do app
(ex.: `meu-app`) → ao terminar, baixe o APK em *Artifacts*.
O APK é de teste (debug): instala no Android permitindo "fontes desconhecidas".
Para publicar na Play Store é preciso conta Google Play Console e APK/AAB assinado.

## Limites honestos

- **App nativo de iPhone (App Store / arquivo .ipa) não é automatizável de graça:** exige
  conta Apple Developer (paga, anual), um Mac/Xcode e revisão da Apple. Para uso próprio,
  o PWA (Parte 3) entrega a mesma experiência de ícone + tela cheia + offline.
- Os apps ficam em endereço **público**. Não coloque dados de clientes ou informações
  sigilosas dentro do HTML.
- Dados salvos pelo app (localStorage) ficam no próprio aparelho.

## Plano B — se o upload da pasta `.github` falhar

No repositório: **Add file** → **Create new file** → no nome digite
`.github/workflows/publicar.yml` (as barras criam as pastas) → cole o conteúdo do
arquivo `publicar.yml` do ZIP → **Commit**. Repita para `gerar-apk-android.yml` se quiser.
