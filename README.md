# Flatpak no HD Externo

Um app GTK simples para instalar programas Flatpak em outro HD (externo ou
interno secundário) em vez de encher o disco do sistema. Pensado para quem
tem pouco espaço no disco principal mas um HD grande sobrando.

Interface disponível em **Português, English, Español, Français, Deutsch e
Italiano** (troca pelo seletor no topo da janela).

## Funcionalidades

- **Formatar um HD** (NTFS/exFAT/sem formato) para ext4, direto pelo app.
- **Configurar um HD** como uma instalação Flatpak própria (`/etc/flatpak/installations.d`),
  isolada da instalação padrão do sistema.
- **Detectar repositório já existente**: se o HD já tiver um repositório Flatpak
  pronto (de um uso anterior, neste PC ou noutro), o app só registra, sem recriar nada.
  Para isso, escolha a mesma pasta e use o mesmo nome de antes.
- **Buscar e instalar** programas do Flathub diretamente no HD escolhido.
- **Instalar arquivos baixados** pelo navegador (`.flatpak` ou `.flatpakref`).
- **Remover programas** e **desfazer a configuração** de um HD quando não precisar mais.
- **Habilitar o Flathub** quando ele faltar ou estiver desativado.
- Ícones dos programas e aviso quando o HD não está conectado.
- Vários HDs configurados ao mesmo tempo, trocando entre eles por um menu.

## Requisitos

- Linux com GTK 3 e PyGObject (`python3-gi`)
- [`flatpak`](https://flatpak.org/)
- `pkexec` / PolicyKit (para as poucas operações que exigem administrador:
  formatar, configurar e desfazer um HD, e cadastrar o repositório de um
  arquivo baixado)
- `util-linux` (`lsblk`, `findmnt`, `blkid` — já vem por padrão na maioria das distros)

Instale as dependências, por exemplo no Debian/Ubuntu:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 flatpak pkexec
```

No Fedora:

```bash
sudo dnf install python3-gobject gtk3 flatpak polkit
```

## Instalação e uso

```bash
git clone https://github.com/microstfhelderlan/flatpak-no-hd-externo.git
cd flatpak-no-hd-externo
sh instalar.sh          # coloca o app no menu
# ou, só para testar: python3 flatpak_hd.py
```

**Execute sem `sudo`** — o app mesmo pede a senha de administrador (via `pkexec`)
só quando precisa.

Passo a passo dentro do app:

1. **Preparar um HD**: se o HD ainda não estiver em ext4/btrfs/xfs, use
   "Formatar HD..." (isso apaga tudo na partição escolhida). Depois, escolha
   uma pasta dentro do HD e clique em "Configurar HD".
2. **Escolher onde instalar**: selecione, no menu, qual HD configurado vai
   receber o programa.
3. **Buscar e instalar programas**: procure pelo nome no Flathub e instale ou
   remova o que quiser.
4. **Instalar arquivo baixado**: se você baixou um `.flatpak` ou `.flatpakref`
   pelo navegador (em vez de buscar pelo Flathub), use essa opção para
   instalá-lo no HD escolhido.

## Avisos

- "Formatar HD" **apaga tudo** na partição escolhida, sem volta. Confira a
  partição certa antes de confirmar.
- "Desfazer este HD..." remove a pasta de programas criada pelo app nesse HD.
- Por segurança, a formatação não mostra discos em uso pelo sistema, discos
  internos com partição de boot, partições listadas no `/etc/fstab` nem
  partições menores que 8 GB.

## Contribuindo

Sugestões, correções e traduções são bem-vindas — veja [CONTRIBUTING.md](CONTRIBUTING.md).

## Licença

Copyright (c) 2026 Helderlan Marinho. Todos os direitos reservados.
