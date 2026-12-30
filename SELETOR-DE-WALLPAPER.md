# Seletor de Wallpaper — instalação, correção e uso (NixOS + Hyprland)

Arquivo de referência para o seletor que fica em `~/.config/waybar/scripts/`
(cópia-fonte em `~/hyprland/waybar/scripts/`).

---

## 1. O que estava quebrado (resumo)

A galeria morria antes de abrir a janela por causa do ambiente Python/GTK do NixOS:

1. **`GI_TYPELIB_PATH` incompleto** — `/etc/nixos/configuration.nix:108` definia apenas
   os diretórios de `gtk3` e `gdk-pixbuf`, omitindo typelibs transitivos
   (`cairo`, `xlib`, `Pango`, `HarfBuzz`, `glib`, `at-spi`, `json-glib`, ...).
   Resultado: `ImportError: Typelib file for namespace 'xlib' / 'cairo' / 'Pango' not found`.
2. **Python sem PyGObject primeiro no `PATH`** — `~/.nix-profile/bin/python3` é um
   Python 3.14 puro (`ModuleNotFoundError: No module named 'gi'`). O Python com
   `pygobject3` é `/run/current-system/sw/bin/python3`.
   O guia antigo sugeria `env PATH=/usr/bin:/bin`, mas **`/usr/bin/python3` não existe no NixOS**.
3. **Barra duplicada ao aplicar wallpaper** — o `wallpaper-picker.sh` usava
   `pkill -x waybar`, mas no NixOS o wrapper do Waybar roda com `comm`
   `.waybar-wrapped`, então a barra antiga nunca era morta e cada aplicação
   iniciava uma nova barra (além de duplicar `cava-waybar.py`/`cava`).
4. **Sem imagens disponíveis** — `~/Imagens` estava vazio e
   `~/.local/share/wallpapers` não existia, então a galeria abria vazia e
   `--apply-current` falhava no boot (o `hyprpaper.conf` apontava para um PNG inexistente).

---

## 2. O que precisa estar instalado

No NixOS, tudo já está listado em `/etc/nixos/configuration.nix` (`environment.systemPackages`):

```nix
environment.systemPackages = with pkgs; [
  hyprland
  hyprpaper
  waybar
  ffmpeg            # classify-wallpaper.py lê a amostra da imagem
  gtk3
  gdk-pixbuf
  xdg-utils         # xdg-open (botão "Abrir pasta Imagens")
  gobject-introspection
  rofi
  (python3.withPackages (ps: with ps; [
    pygobject3      # módulo gi — necessário para GTK3 no Python
  ]))
];
```

Equivalente no Arch Linux (caso queira reproduzir em outra máquina):

```bash
sudo pacman -S ffmpeg hyprland hyprpaper waybar gtk3 python-gobject gdk-pixbuf2 xdg-utils
```

> Não é necessário Pillow nem ImageMagick (`magick`): o classificador usa `ffmpeg`.

---

## 3. Correção permanente do sistema (opcional, recomendo)

A causa raiz é a linha 108 de `/etc/nixos/configuration.nix`:

```nix
# ❌ ERRADO — deixa fora os typelibs dos quais gtk3 depende
environment.sessionVariables = {
  GI_TYPELIB_PATH = "${pkgs.gtk3}/lib/girepository-1.0:${pkgs.gdk-pixbuf}/lib/girepository-1.0";
};
```

**Remova esse bloco** (o `gobject-introspection` embrulhado do NixOS já monta
`GI_TYPELIB_PATH` completo) e aplique como root:

```bash
sudo nixos-rebuild switch
```

Se preferir manter a variável, ela precisa incluir o fecho do gtk3, por exemplo:

```nix
environment.sessionVariables = {
  GI_TYPELIB_PATH = "${pkgs.gtk3}/lib/girepository-1.0:${pkgs.gdk-pixbuf}/lib/girepository-1.0:${pkgs.pango}/lib/girepository-1.0:${pkgs.cairo}/lib/girepository-1.0:${pkgs.gobject-introspection}/lib/girepository-1.0";
};
```

**Mesmo sem essa mudança no sistema**, os scripts já foram corrigidos e funcionam:
`gtk_runtime.py` reconstrói `GI_TYPELIB_PATH` em tempo de execução a partir do
fecho do gtk3 (`nix-store -q --requisites`) e relança o script com
`/run/current-system/sw/bin/python3` quando o `python3` do `PATH` não tem `gi`.

---

## 4. Arquivos que foram criados / arrumados

Todos em `~/.config/waybar/scripts/` (e sincronizados em `~/hyprland/waybar/scripts/`):

| Arquivo | Situação |
| --- | --- |
| `gtk_runtime.py` | **novo** — `ensure_gtk_runtime()`: corrige `GI_TYPELIB_PATH` e escolhe um Python com PyGObject/GTK3 antes de `import gi` |
| `wallpaper-gallery.py` | chama `ensure_gtk_runtime()` no topo; lista `~/Imagens` **e** `~/.local/share/wallpapers` |
| `choose-wallpaper.py` | chama `ensure_gtk_runtime()` no topo (seletor legado) |
| `wallpaper-picker.sh` | **corrigido** — `waybar_pids()`/`restart_waybar()` matam o Waybar pelo argv (`.waybar-wrapped`), limpam `cava-waybar.py`/`cava` órfãos e sobem **uma** barra com `setsid -f`; entry point do atalho e dos modos `--apply-*` |
| `classify-wallpaper.py` | inalterado; usa `ffmpeg` e imprime `mocha`, `aurora-grove`, `rose-dusk` ou `ember-horizon` |

Permissão necessária: `chmod +x ~/.config/waybar/scripts/wallpaper-picker.sh`.

### Wallpapers padrão criados em `~/.local/share/wallpapers/`

| Arquivo | Perfil |
| --- | --- |
| `mocha-orbit.png` | `mocha` |
| `aurora-grove.png` | `aurora-grove` |
| `rose-dusk.png` | `rose-dusk` |
| `ember-horizon.png` | `ember-horizon` |

Cada um foi gerado com as cores da respectiva paleta e é classificado corretamente
por `classify-wallpaper.py`. Eles atendem `hyprpaper.conf`, `--set-profile` e o
fallback de `--apply-current`. Você pode substituí-los por suas próprias imagens
(com os mesmos nomes) ou adicionar PNG/JPG/WebP em `~/Imagens`.

### Arquivos de apoio que devem existir

- Paletas: `~/.config/waybar/palettes/{mocha,aurora-grove,rose-dusk,ember-horizon}.css`
- Symlink ativo: `~/.config/waybar/palette.css` → `palettes/<perfil>.css`
- Temas Rofi: `~/.config/rofi/themes/{mocha,aurora-grove,rose-dusk,ember-horizon}.rasi`
- Symlink ativo: `~/.config/rofi/themes/current.rasi` → `<perfil>.rasi`
- Estado: `~/.local/state/desktop-theme` e `~/.local/state/desktop-wallpaper`
- `~/.config/hypr/hyprpaper.conf`: `ipc = on`, `splash = false`,
  `wallpaper { monitor = HDMI-A-1; path = /home/vibewill/.local/share/wallpapers/mocha-orbit.png; fit_mode = cover; }`
- `MONITOR="HDMI-A-1"` em `wallpaper-picker.sh` (confira com `hyprctl monitors` se trocar de monitor)

---

## 5. Como abrir / usar

```bash
# Atalho configurado: Super + W (hyprland.lua:296)
# Ou manualmente:
~/.config/waybar/scripts/wallpaper-picker.sh

# Abrir direto em pré-visualização (sem aplicar):
python3 ~/.config/waybar/scripts/wallpaper-gallery.py --preview ~/Imagens/foto.jpg

# Aplicar um arquivo direto (classifica a paleta e troca tudo):
~/.config/waybar/scripts/wallpaper-picker.sh --apply-file ~/Imagens/foto.jpg

# Aplicar um perfil padrão:
~/.config/waybar/scripts/wallpaper-picker.sh --set-profile mocha

# Reaplicar o estado salvo (usado no boot do Hyprland):
~/.config/waybar/scripts/wallpaper-picker.sh --apply-current
```

Na galeria: clique em **Pré-visualizar** → **Aplicar wallpaper**. A prévia sozinha
não altera o fundo. Evite vírgula no nome do arquivo (o formato do hyprpaper usa vírgula).

### Botão opcional no Waybar

`~/.config/waybar/config.jsonc` não tem botão do seletor. Para adicionar, inclua
`"custom/wallpaper"` em `"modules-right"` e o objeto:

```jsonc
"custom/wallpaper": {
  "format": "",
  "tooltip": "Escolher wallpaper",
  "on-click": "/home/vibewill/.config/waybar/scripts/wallpaper-picker.sh"
}
```

Depois: `pkill -x waybar && waybar -c ~/.config/waybar/config.jsonc -s ~/.config/waybar/style.css >/dev/null 2>&1 &`

---

## 6. Verificação rápida

```bash
# 1. Python com GTK3 (deve imprimir "GTK OK"):
/run/current-system/sw/bin/python3 -c 'import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk, Gdk, GdkPixbuf; print("GTK OK")'

# 2. A galeria abre sem erro (timeout só para não ficar preso no terminal):
timeout 3 python3 ~/.config/waybar/scripts/wallpaper-gallery.py; echo $?   # 124 = janela aberta ok

# 3. Classificador:
for f in ~/.local/share/wallpapers/*.png; do printf '%s -> ' "$(basename "$f")"; python3 ~/.config/waybar/scripts/classify-wallpaper.py "$f"; done

# 4. Hyprland, monitor, hyprpaper:
hyprctl monitors
hyprctl hyprpaper listactive

# 5. Estado e links:
cat ~/.local/state/desktop-theme ~/.local/state/desktop-wallpaper
ls -l ~/.config/waybar/palette.css ~/.config/rofi/themes/current.rasi

# 6. Deve haver exatamente UMA barra (e um cava-waybar.py):
ps -eo pid,ppid,comm,args | grep -iE 'waybar|cava' | grep -v grep
```

---

## 7. Solução de problemas

| Sintoma | Causa / correção |
| --- | --- |
| `No module named 'gi'` | `python3` do `PATH` sem pygobject3; use `/run/current-system/sw/bin/python3` ou rode pelo `wallpaper-picker.sh` (o `gtk_runtime.py` resolveriza) |
| `Typelib file for namespace 'xlib'/'cairo'/'Pango' not found` | `GI_TYPELIB_PATH` incompleto em `/etc/nixos/configuration.nix:108`; remova o override ou deixe `gtk_runtime.py` corrigir em runtime |
| `No GSettings schemas are installed` (no `choose-wallpaper.py` fora da sessão) | rode dentro da sessão Hyprland ou com o `XDG_DATA_DIRS` da sessão; não afeta a galeria |
| Aparece **mais de uma barra** do Waybar ao trocar o wallpaper | `pkill -x waybar` não mata o wrapper `.waybar-wrapped` do NixOS; use `restart_waybar` do `wallpaper-picker.sh` (já corrigido) e mate as barras extras com `pkill -f '^waybar([[:space:]]|$)'` |
| `Wallpaper não encontrado` / tela preta no boot | falta `~/.local/share/wallpapers/<perfil>.png` ou o caminho em `~/.local/state/desktop-wallpaper` aponta para arquivo removido; recrie os PNGs e rode `--apply-current` |
| `O caminho não pode conter vírgula` | renomeie a imagem sem vírgula |
| `não consegui ler essa imagem` | `ffmpeg` não conseguiu decodificar; use PNG, JPEG ou WebP válido |
| Nada acontece ao apertar `Super + W` | confira `hyprctl monitors` (o nome do monitor em `MONITOR` do script) e `hyprctl hyprpaper listactive` (hyprpaper precisa estar rodando); rode `~/.config/waybar/scripts/wallpaper-picker.sh` no terminal para ver o erro |
