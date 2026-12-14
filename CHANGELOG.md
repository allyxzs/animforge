# Changelog — AnimForge

Todas as mudanças notáveis deste projeto são registradas aqui, em pt-BR.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

> Registro retrospectivo da versão atual a partir do `README.md`: o README não
> informa a data de lançamento da 1.0.0, por isso nenhuma data é inventada aqui.

## [Não publicado]

### Acessibilidade

- Foco visível ao navegar por teclado (`:focus-visible` com contorno de 3px),
  para deixar claro qual controle está selecionado sem usar o mouse.

## [1.0.0]

### Adicionado

- Editor de grade pixel art 16×16 (com opção 32×32): lápis, borracha,
  preenchimento (flood fill) e conta-gotas, paleta com as cores da Lia e cor
  personalizada, zoom, grade visível e desfazer/refazer (Ctrl+Z / Ctrl+Y).
- Timeline com até 24 frames: miniaturas clicáveis, adicionar, duplicar,
  excluir, mover e limpar frame.
- Onion skin com o frame anterior em vermelho fantasma e o próximo em azul.
- Prévia animada com play/pause, velocidade de 1 a 24 fps e modo ping-pong.
- Importação de PNG por botão ou arrastando: como 1 frame ou como folha de
  sprites fatiada por colunas.
- Exportação em GIF animado (codificador GIF89a com LZW em JS puro), folha de
  sprites em PNG com fundo transparente e JSON próprio do AnimForge.
- Biblioteca de animações salvas no navegador, com autosave da atual.
- Presets "Lia andando" e "Slime pulando", e a Lia de mascote no cabeçalho.
- Arquivo único (`index.html`), HTML + CSS + JS puro, zero dependências;
  nada é enviado para servidor.

### Verificação registrada no README

- Playwright + headless Chromium: 31/31 verificações, zero erros de JS.
