# 🎬 AnimForge — Editor de animação de sprites pixel art para jogos

![CI](https://img.shields.io/github/actions/workflow/status/allyxzs/animforge/ci.yml?branch=main) ![HTML](https://img.shields.io/badge/HTML-5-orange) ![CSS](https://img.shields.io/badge/CSS-3-blue) ![JS](https://img.shields.io/badge/JS-puro-yellow) ![zero dependências](https://img.shields.io/badge/dependências-zero-brightgreen) ![pt-BR](https://img.shields.io/badge/idioma-pt--BR-green) ![arquivo único](https://img.shields.io/badge/arquivo-único-blueviolet) ![versão 1.0.0](https://img.shields.io/badge/versão-1.0.0-ff5c8a) ![MIT](https://img.shields.io/badge/licença-MIT-green)

Desenhe sprites pixel art frame a frame, veja a animação rodando na hora e exporte GIF animado, folha de sprites ou JSON. Sem instalar nada, sem servidor.

![Demonstração](assets/demo.gif)

## ✨ O que ele faz

- **Editor de grade pixel art 16×16** (com opção 32×32, que reinicia o desenho com confirmação): lápis, borracha, preenchimento (flood fill) e conta-gotas; paleta com as cores da Lia e cores extras, mais cor personalizada; zoom do canvas e grade visível; desfazer/refazer (Ctrl+Z / Ctrl+Y).
- **Timeline com até 24 frames** — miniaturas clicáveis, adicionar, duplicar, excluir, mover para os lados e limpar frame.
- **Onion skin** — mostra o frame anterior em vermelho fantasma e o próximo em azul fantasma por baixo do desenho, para acertar o movimento.
- **Prévia animada** — canvas grande com play/pause, velocidade de 1 a 24 fps (slider + número) e modo ping-pong (vai-e-volta).
- **Importar PNG** — por botão ou arrastando o arquivo: como 1 frame (redimensionado para a grade) ou como folha de sprites (informe as colunas para fatiar em N frames).
- **Exportar** — GIF animado (codificador GIF89a com LZW escrito em JS puro), folha de sprites em PNG (frames em linha, fundo transparente) e JSON próprio do AnimForge.
- **Biblioteca** — salve animações com nome no navegador, com autosave da animação atual.
- **2 presets** — "Lia andando" (4 frames a partir do sprite 16×16 da Lia, pernas alternando) e "Slime pulando" (4 frames procedurais com squash & stretch).
- **Lia de mascote** — o sprite 16×16 dela no cabeçalho.

## 🚀 Como usar

1. Abra o site (ou o `index.html` direto no navegador — não precisa de servidor)
2. A Lia já abre andando em 4 frames — pinte um pixel no editor e veja a prévia mudar
3. Use a timeline para adicionar ou duplicar frames e o onion skin para acertar o movimento entre eles
4. Exporte em GIF animado, folha PNG ou JSON — ou salve na biblioteca com um nome

![Editor com a Lia andando](assets/print-editor.png)
![Slime pulando na prévia animada](assets/print-animacao.png)

## ⌨️ Atalhos

| Ação | O que faz |
|---|---|
| B / E / G / I | Lápis / borracha / preencher / conta-gotas |
| Ctrl+Z / Ctrl+Y | Desfazer / refazer |
| Espaço | Tocar / pausar a prévia |
| Clique na miniatura | Editar aquele frame |

## 🛠️ Como funciona

- **Arquivo único** (`index.html`), HTML + CSS + JS puro, **zero dependências**
- Cada animação é `{app: "animforge", version, name, size, fps, frames}` — cada frame é uma grade de cores hexadecimais (ou `null` para transparente)
- O GIF é gerado por um codificador GIF89a com compressão LZW escrito em JavaScript, com paleta global (índice 0 reservado para transparente), extensão Netscape para loop infinito e atraso por frame calculado a partir do FPS
- A folha PNG tem `frames × tamanho` de largura e `tamanho` de altura, com fundo transparente
- Na importação de PNG, pixels brancos puros (255, 255, 255) viram transparente; a imagem é redimensionada para a grade (1 frame) ou fatiada por colunas (folha)
- Animações salvas e autosave vivem em `localStorage` (`animforge_saved_v1` e `animforge_current_v1`)
- Nada é enviado para servidor nenhum — tudo acontece no seu navegador

## ✅ Verificação

Testado com Playwright + headless Chromium, **31/31 verificações, zero erros de JS**:

- mascote Lia desenhado (166 pixels opacos) e preset Lia com 4 frames distintos, prévia animando;
- desenhar com o mouse, apagar, preencher e conta-gotas alteram o pixel certo;
- timeline adiciona, duplica, move para os dois lados, exclui e limpa frame;
- onion skin liga/desliga e muda o desenho do editor; FPS 24 avança a prévia e FPS 1 quase não avança;
- **importar PNG por drag-and-drop cria frame com o pixel certo e folha de 4 colunas cria 4 frames**;
- **GIF exportado é válido no Pillow** — formato GIF, número de frames correto (9/9 no teste) e tamanho 16×16;
- folha PNG exportada com largura = frames × tamanho; JSON exporta e reimporta igual; JSON de outro app e texto que não é JSON são rejeitados sem alterar nada;
- preset Slime com 4 frames distintos; biblioteca salva e sobrevive a reload; autosave sobrevive a reload; undo/redo restauram o pixel;
- layout sem overflow em 390 px de largura.

Prints e GIF acima são capturas reais do app rodando.

## ⚠️ Limites honestos

- O GIF exportado usa um **codificador simples, sem otimização de paleta por frame** — animações com muitas cores diferentes por frame podem ficar maiores do que num codificador otimizado.
- Animações salvas e autosave vivem **só nesse navegador** (localStorage) — trocar de navegador ou limpar os dados apaga tudo. Use o JSON para guardar.
- Importar folha de sprites exige imagens com **fundo transparente ou branco puro** — fundos coloridos não ficam transparentes.
- A grade 32×32 **reinicia o desenho** (é preciso confirmar clicando de novo no seletor).
- A animação é um ciclo simples de frames desenhados à mão — não há interpolação automática entre frames nem camadas.

## 💜 Feito com

AnimForge é parte da família Forge — feito para o fluxo de pixel art e música do Lia Adventure, junto com o [BeatForge](https://allyxzs.github.io/beatforge/) (beat maker), o [PixelForge](https://allyxzs.github.io/pixelforge/) (editor de pixel art), o [PaletteForge](https://allyxzs.github.io/paletteforge/) (extrator de paletas), o [TileForge](https://allyxzs.github.io/tileforge/) (mapas em tiles), o [SfxForge](https://allyxzs.github.io/sfxforge/) (efeitos sonoros), o [StoryForge](https://allyxzs.github.io/storyforge/) (diálogos) e o [CharForge](https://allyxzs.github.io/charforge/) (criador de personagens).

Feito com ♥ e JavaScript puro — suas animações nunca saem do seu navegador.
