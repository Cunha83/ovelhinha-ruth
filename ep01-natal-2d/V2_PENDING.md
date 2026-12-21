# Pendências para Versão 2 (Pós-Reset da Cota Nano Banana)

> **Atualização v1.1 — Renomeação da Personagem:** A personagem passou a se chamar **Ovelhinha Ruth** (em referência à Rute bíblica). Título oficial: *"O Nascimento de Jesus — História de Natal para Crianças | Ovelhinha Ruth"*. Visual inalterado (mesma ovelhinha branca de lacinho amarelo das referências oficiais).

Este arquivo registra os itens deixados para a **Versão 2** devido ao esgotamento temporário da cota do modelo Nano Banana (`HTTP 429 RESOURCE_EXHAUSTED`), sem bloquear a entrega da **Versão 1 / 1.1** do vídeo longo, Thumbnail e Shorts.

## 1. Cenas do Vídeo Longo (`1920x1080`)
- **`assets/scenes/s05.png` (Cena 5 — Jesus na manjedoura):** Atualmente gerada por composição central da versão vertical `s05_9x16.jpg` com preenchimento desfocado lateral (`blurred background fill`). **Para v2:** regenerar em `16:9` nativo via Nano Banana.
- **`assets/scenes/s08.png` (Cena 8 — Pastores visitam Jesus):** Atualmente usando fallback da `s07.jpg` com movimento Ken Burns diferenciado. **Para v2:** regenerar cena dedicada em `16:9` com pastores ajoelhados diante da manjedoura, Maria segurando Jesus e Lili com patinhas juntas em oração.
- **`assets/scenes/s12b.png` (Cena 12b — Oração e despedida, parte final):** Atualmente usando fallback da `s12a.jpg` com movimento Ken Burns diferenciado. **Para v2:** regenerar cena dedicada em `16:9` com Lili de olhos abertos, sorrindo, acenando e mandando um beijo.

## 2. Shorts (`1080x1920`, 9:16)
- **Short 1 (`short1_anjos_pastores_9x16.mp4` — PROVISÓRIO):** Não publicar antes da v2. A imagem `assets/shorts/s06_9x16.jpg` apresentou erro anatômico (Lili com um bracinho extra). **Para v2:** regenerar `s06_9x16` com anatomia correta (4 membros, boquinha em "O" de espanto) e re-renderizar o Short 1 (`python build_video.py --target shorts`).
- **Short 2 (`short2_manjedoura_9x16.mp4` — LIBERADO):** Aprovado para publicação imediata.

## 3. Como atualizar para a v2 após o reset da cota
1. Gerar as 4 imagens nativas (`s05.png`, `s08.png`, `s12b.png` em 16:9; `s06_9x16.png` em 9:16) usando as referências em `references/`.
2. Substituir os arquivos em `assets/scenes/` e `assets/shorts/`.
3. Executar:
   ```powershell
   python ovelhinha-lili-natal\build_video.py --target all
   ```
