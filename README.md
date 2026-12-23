# Ovelha Ruth — Canal Infantil Cristão

Projeto dedicado ao canal infantil cristão **Ovelha Ruth** (conteúdo *made-for-kids*, `pt-BR`, 3 a 7 anos).

## Estrutura do Projeto

- **`episodio-01-natal-3d/`** — Produção 3D fofa (iniciada em 20/12/2026)
  - `references/ruth_3d_sheet.jpg`: Folha oficial 3D quadrúpede da Ovelha Ruth (exatamente 4 patas, lacinho amarelo, bochechas rosadas).
  - `assets/chars/humanos_3d_sheet.jpg`: Folha fixa dos personagens humanos/anjos 3D (Maria, José, Anjo Gabriel).
  - `cenas/cena01.mp4` .. `cenas/cena12.mp4`: 12 cenas com animação real pelo Google Flow (`1920x1080`, `30fps`, `15.0s` cada, **mudas**, auditadas quadro a quadro com 4 patas).
  - `cenas_flow_raw/`: Clipes originais baixados do Google Flow (`8s`, `720p`).
  - `audit_cena*_flow.jpg`: Folhas de auditoria quadro a quadro (8 frames por cena).
  - `process_flow_scenes.py`: Script FFmpeg para padronizar os clipes em `1920x1080`, `30fps`, `15s`, mudos.
- **`episodio-01-natal-2d/`** — Versão inicial 2D storybook (17/12/2026)
  - `script_scenes.json`, `generate_audio.py`, `build_video.py`, `prepare_fallbacks_and_thumb.py`
  - `thumbnail_1280x720.png` (`JESUS NASCEU!`), `short1_anjos_pastores_9x16.mp4` (provisório), `short2_manjedoura_9x16.mp4` (liberado)
  - `V2_PENDING.md`: Registro de pendências da versão 2D.
- **`docs/`** — Especificação técnica e plano de implementação.

## Regra de Ouro da Personagem
Ruth é uma ovelhinha bebê **quadrúpede**, sempre sobre **exatamente 4 patas** (2 dianteiras e 2 traseiras), lã branca fofa cacheada, rosto bege claro, olhos castanhos grandes com cílios, bochechas rosadas e lacinho amarelo no topo da cabeça. Nunca bípede, sem braços/mãos, sem texto nas cenas.

## Política Infantil
- CTA dirigido exclusivamente aos **pais** (like, inscrição e compartilhamento). **Nunca** pedir comentários.
- Nunca chamar crianças de "meu amor". Usar meu amigo/minha amiga, meu querido/minha querida.
