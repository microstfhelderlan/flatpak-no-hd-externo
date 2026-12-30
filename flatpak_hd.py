#!/usr/bin/env python3
"""Flatpak no HD Externo: instala Flatpaks em outros HDs. Execute SEM sudo."""
import configparser, glob, json, os, re, shutil, subprocess, sys, threading
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk, GdkPixbuf

CONF_DIR = "/etc/flatpak/installations.d"
FLATHUB = "https://dl.flathub.org/repo/flathub.flatpakrepo"
PARTICOES_DE_BOOT = ("c12a7328-f81f-11d2-ba4b-00a0c93ec93b",  # EFI
                     "de94bba4-06d1-4d40-a16a-bfd50179d6ac",  # recuperação do Windows
                     "0xef", "0x27")

IDIOMAS = {"pt": "Português", "en": "English", "es": "Español",
           "fr": "Français", "de": "Deutsch", "it": "Italiano"}
ARQ_IDIOMA = os.path.join(GLib.get_user_config_dir(), "flatpak-no-hd-externo", "idioma")
# texto em português: (en, es, fr, de, it)
TRADUCOES = {
    "O HD não está conectado (a pasta %s não existe).":
        ("The drive is not connected (folder %s does not exist).",
         "El disco no está conectado (la carpeta %s no existe).",
         "Le disque n'est pas connecté (le dossier %s n'existe pas).",
         "Das Laufwerk ist nicht verbunden (Ordner %s fehlt).",
         "Il disco non è collegato (la cartella %s non esiste)."),
    "Selecione um programa na lista primeiro.":
        ("Select an app in the list first.", "Primero selecciona un programa de la lista.",
         "Sélectionnez d'abord une appli dans la liste.", "Zuerst ein Programm in der Liste wählen.",
         "Seleziona prima un programma nella lista."),
    "Habilitar Flathub":
        ("Enable Flathub", "Habilitar Flathub", "Activer Flathub", "Flathub aktivieren", "Attiva Flathub"),
    "O Flathub não está habilitado neste HD.":
        ("Flathub is not enabled on this drive.", "Flathub no está habilitado en este disco.",
         "Flathub n'est pas activé sur ce disque.", "Flathub ist auf diesem Laufwerk nicht aktiviert.",
         "Flathub non è attivo su questo disco."),
    "O Flathub não está habilitado no sistema.":
        ("Flathub is not enabled on the system.", "Flathub no está habilitado en el sistema.",
         "Flathub n'est pas activé sur le système.", "Flathub ist im System nicht aktiviert.",
         "Flathub non è attivo nel sistema."),
    '\nExecutando: %s...\n':
        ('\nRunning: %s...\n', '\nEjecutando: %s...\n', '\nExécution : %s...\n', '\nAusführen: %s...\n', '\nEsecuzione: %s...\n'),
    '1. Preparar um HD (escolha uma pasta dentro dele)':
        ('1. Set up a drive (choose a folder inside it)', '1. Preparar un disco (elige una carpeta dentro de él)', '1. Préparer un disque (choisissez un dossier dessus)', '1. Laufwerk einrichten (Ordner darauf wählen)', '1. Preparare un disco (scegli una cartella al suo interno)'),
    'Pasta no HD':
        ('Folder on the drive', 'Carpeta en el disco', 'Dossier sur le disque', 'Ordner auf dem Laufwerk', 'Cartella sul disco'),
    'Nome (ex.: hd2)':
        ('Name (e.g. hd2)', 'Nombre (ej.: hd2)', 'Nom (ex. : hd2)', 'Name (z. B. hd2)', 'Nome (es.: hd2)'),
    'Configurar HD':
        ('Set up drive', 'Configurar disco', 'Configurer le disque', 'Laufwerk einrichten', 'Configura disco'),
    '2. Escolher onde instalar':
        ('2. Choose where to install', '2. Elegir dónde instalar', '2. Choisir où installer', '2. Installationsziel wählen', '2. Scegliere dove installare'),
    '3. Buscar e instalar programas':
        ('3. Search and install apps', '3. Buscar e instalar programas', '3. Chercher et installer', '3. Programme suchen und installieren', '3. Cercare e installare programmi'),
    'Ex.: vlc, gimp, discord':
        ('E.g. vlc, gimp, discord', 'Ej.: vlc, gimp, discord', 'Ex. : vlc, gimp, discord', 'z. B. vlc, gimp, discord', 'Es.: vlc, gimp, discord'),
    'Buscar':
        ('Search', 'Buscar', 'Chercher', 'Suchen', 'Cerca'),
    'Ver instalados':
        ('Show installed', 'Ver instalados', 'Voir les installés', 'Installierte zeigen', 'Vedi installati'),
    'Programa':
        ('App', 'Programa', 'Programme', 'Programm', 'Programma'),
    'Instalar selecionado':
        ('Install selected', 'Instalar seleccionado', 'Installer la sélection', 'Auswahl installieren', 'Installa selezionato'),
    'Remover selecionado':
        ('Remove selected', 'Quitar seleccionado', 'Retirer la sélection', 'Auswahl entfernen', 'Rimuovi selezionato'),
    '\n✔ Concluído\n':
        ('\n✔ Done\n', '\n✔ Terminado\n', '\n✔ Terminé\n', '\n✔ Fertig\n', '\n✔ Completato\n'),
    '\n✘ Falhou (veja a mensagem acima)\n':
        ('\n✘ Failed (see the message above)\n', '\n✘ Falló (mira el mensaje de arriba)\n', '\n✘ Échec (voir le message ci-dessus)\n', '\n✘ Fehlgeschlagen (siehe Meldung oben)\n', '\n✘ Errore (vedi il messaggio sopra)\n'),
    'Primeiro configure ou escolha um HD.':
        ('Set up or choose a drive first.', 'Primero configura o elige un disco.', "Configurez ou choisissez d'abord un disque.", 'Zuerst ein Laufwerk einrichten oder wählen.', 'Prima configura o scegli un disco.'),
    'Escolha uma pasta e use um nome sem espaços ou acentos.':
        ('Choose a folder and use a name without spaces or accents.', 'Elige una carpeta y usa un nombre sin espacios ni acentos.', 'Choisissez un dossier et un nom sans espaces ni accents.', 'Ordner wählen und Namen ohne Leerzeichen oder Umlaute verwenden.', 'Scegli una cartella e un nome senza spazi né accenti.'),
    'Esse nome já está em uso.':
        ('This name is already in use.', 'Ese nombre ya está en uso.', 'Ce nom est déjà utilisé.', 'Dieser Name wird bereits verwendet.', 'Questo nome è già in uso.'),
    "Esse HD usa '%s'. É preciso ext4, btrfs ou xfs.":
        ("This drive uses '%s'. It must be ext4, btrfs or xfs.", "Este disco usa '%s'. Debe ser ext4, btrfs o xfs.", "Ce disque utilise '%s'. Il faut ext4, btrfs ou xfs.", "Dieses Laufwerk nutzt '%s'. Nötig ist ext4, btrfs oder xfs.", "Questo disco usa '%s'. Serve ext4, btrfs o xfs."),
    'Essa pasta está no disco do sistema, não em outro HD. Continuar?':
        ('This folder is on the system disk, not on another drive. Continue?', 'Esta carpeta está en el disco del sistema, no en otro disco. ¿Continuar?', 'Ce dossier est sur le disque système. Continuer ?', 'Dieser Ordner liegt auf der Systemplatte. Fortfahren?', 'Questa cartella è sul disco di sistema. Continuare?'),
    "Esse HD não está no fstab e pode não montar ao ligar o PC. Ative a montagem automática no app 'Discos'. Continuar?":
        ("This drive is not in fstab and may not mount at startup. Enable auto-mount in the 'Disks' app. Continue?", "Este disco no está en fstab y puede no montarse al encender. Activa el montaje automático en 'Discos'. ¿Continuar?", "Ce disque n'est pas dans fstab et risque de ne pas être monté au démarrage. Activez le montage automatique dans 'Disques'. Continuer ?", "Dieses Laufwerk steht nicht in fstab und wird evtl. beim Start nicht eingehängt. Automatisches Einhängen in 'Laufwerke' aktivieren. Fortfahren?", "Questo disco non è in fstab e potrebbe non montarsi all'avvio. Attiva il montaggio automatico in 'Dischi'. Continuare?"),
    "Este HD está no fstab sem a opção 'nofail'. Com ele desconectado, o PC pode não iniciar normalmente. Continuar?":
        ("This drive is in fstab without 'nofail'. If it is unplugged, the PC may not boot normally. Continue?", "Este disco está en fstab sin 'nofail'. Si está desconectado, el PC puede no arrancar bien. ¿Continuar?", "Ce disque est dans fstab sans 'nofail'. Débranché, le PC pourrait mal démarrer. Continuer ?", "Dieses Laufwerk steht ohne 'nofail' in fstab. Ist es getrennt, startet der PC evtl. nicht richtig. Fortfahren?", "Questo disco è in fstab senza 'nofail'. Se scollegato, il PC potrebbe non avviarsi bene. Continuare?"),
    'Instalado! Se o ícone não aparecer no menu, saia da sessão e entre de novo.':
        ('Installed! If the icon is missing from the menu, log out and back in.', '¡Instalado! Si el icono no aparece en el menú, cierra la sesión y vuelve a entrar.', "Installé ! Si l'icône manque dans le menu, reconnectez-vous.", 'Installiert! Fehlt das Symbol im Menü, neu anmelden.', "Installato! Se l'icona manca nel menu, esci e rientra nella sessione."),
    'Remover %s deste HD?':
        ('Remove %s from this drive?', '¿Quitar %s de este disco?', 'Retirer %s de ce disque ?', '%s von diesem Laufwerk entfernen?', 'Rimuovere %s da questo disco?'),
    'Instale primeiro: ':
        ('Install first: ', 'Instala primero: ', "Installez d'abord : ", 'Zuerst installieren: ', 'Installa prima: '),
    'HD interno ou externo em NTFS ou exFAT?':
        ('Internal or external drive in NTFS or exFAT?', '¿Disco interno o externo en NTFS o exFAT?', 'Disque interne ou externe en NTFS ou exFAT ?', 'Internes oder externes Laufwerk mit NTFS oder exFAT?', 'Disco interno o esterno in NTFS o exFAT?'),
    'Formatar HD...':
        ('Format drive...', 'Formatear disco...', 'Formater un disque...', 'Laufwerk formatieren...', 'Formatta disco...'),
    'Formatar HD':
        ('Format drive', 'Formatear disco', 'Formater un disque', 'Laufwerk formatieren', 'Formatta disco'),
    'Nenhuma partição disponível. Discos do sistema, com boot ou configurados no fstab ficam de fora.':
        ('No partition available. System disks, boot disks and partitions in fstab are left out.', 'No hay particiones disponibles. Se excluyen los discos del sistema, de arranque y los que están en fstab.', 'Aucune partition disponible. Les disques système, de démarrage et les partitions dans fstab sont exclus.', 'Keine Partition verfügbar. System- und Startlaufwerke sowie fstab-Partitionen sind ausgeschlossen.', 'Nessuna partizione disponibile. Esclusi i dischi di sistema, di avvio e le partizioni in fstab.'),
    'Cancelar':
        ('Cancel', 'Cancelar', 'Annuler', 'Abbrechen', 'Annulla'),
    'Apagar e formatar':
        ('Erase and format', 'Borrar y formatear', 'Effacer et formater', 'Löschen und formatieren', 'Cancella e formatta'),
    'sem nome':
        ('no name', 'sin nombre', 'sans nom', 'ohne Namen', 'senza nome'),
    'sem formato':
        ('unformatted', 'sin formato', 'non formaté', 'unformatiert', 'non formattato'),
    'Digite APAGAR para liberar o botão':
        ('Type ERASE to enable the button', 'Escribe BORRAR para activar el botón', 'Tapez EFFACER pour activer le bouton', 'LÖSCHEN eingeben, um den Knopf zu aktivieren', 'Scrivi CANCELLA per attivare il pulsante'),
    'APAGAR':
        ('ERASE', 'BORRAR', 'EFFACER', 'LÖSCHEN', 'CANCELLA'),
    'TUDO na partição escolhida será APAGADO, sem volta.\nFaça backup antes. Se usa Windows, confira que não é o disco dele.\nEscolha a partição:':
        ('EVERYTHING on the chosen partition will be ERASED, with no undo.\nBack up first. If you use Windows, make sure this is not its disk.\nChoose the partition:', 'TODO en la partición elegida se BORRARÁ, sin vuelta atrás.\nHaz una copia antes. Si usas Windows, comprueba que no sea su disco.\nElige la partición:', "TOUT sur la partition choisie sera EFFACÉ, sans retour.\nSauvegardez d'abord. Si vous utilisez Windows, vérifiez que ce n'est pas son disque.\nChoisissez la partition :", 'ALLES auf der gewählten Partition wird unwiderruflich GELÖSCHT.\nVorher sichern. Wer Windows nutzt: prüfen, dass es nicht dessen Laufwerk ist.\nPartition wählen:', 'TUTTO nella partizione scelta verrà CANCELLATO, senza ritorno.\nFai prima un backup. Se usi Windows, controlla che non sia il suo disco.\nScegli la partizione:'),
    'Nome do HD (sem espaços):':
        ('Drive name (no spaces):', 'Nombre del disco (sin espacios):', 'Nom du disque (sans espaces) :', 'Laufwerksname (ohne Leerzeichen):', 'Nome del disco (senza spazi):'),
    'Nome inválido ou já em uso. Escolha outro, sem espaços nem acentos.':
        ('Invalid name or already in use. Choose another, without spaces or accents.', 'Nombre no válido o en uso. Elige otro, sin espacios ni acentos.', 'Nom invalide ou déjà utilisé. Choisissez-en un autre, sans espaces ni accents.', 'Name ungültig oder vergeben. Anderen wählen, ohne Leerzeichen oder Umlaute.', 'Nome non valido o già in uso. Scegline un altro, senza spazi né accenti.'),
    'Os discos mudaram. Abra a formatação novamente.':
        ('The disks changed. Open the formatting window again.', 'Los discos cambiaron. Abre de nuevo la ventana de formateo.', 'Les disques ont changé. Rouvrez le formatage.', 'Die Laufwerke haben sich geändert. Formatierung neu öffnen.', 'I dischi sono cambiati. Riapri la formattazione.'),
    'HD formatado e montado em %s. Agora clique em Configurar HD.':
        ('Drive formatted and mounted at %s. Now click Set up drive.', 'Disco formateado y montado en %s. Ahora haz clic en Configurar disco.', 'Disque formaté et monté sur %s. Cliquez sur Configurer le disque.', 'Laufwerk formatiert und unter %s eingehängt. Jetzt auf Laufwerk einrichten klicken.', 'Disco formattato e montato in %s. Ora fai clic su Configura disco.'),
    'INTERNO':
        ('INTERNAL', 'INTERNO', 'INTERNE', 'INTERN', 'INTERNO'),
    'Desfazer este HD...':
        ('Undo this drive...', 'Deshacer este disco...', 'Annuler ce disque...', 'Einrichtung entfernen...', 'Annulla questo disco...'),
    'Escolha um HD que foi configurado por este app.':
        ('Choose a drive that was set up by this app.', 'Elige un disco configurado por esta aplicación.', 'Choisissez un disque configuré par cette application.', 'Ein von dieser App eingerichtetes Laufwerk wählen.', 'Scegli un disco configurato da questa app.'),
    'Desfazer também a montagem automática (fstab)':
        ('Also undo auto-mount (fstab)', 'Deshacer también el montaje automático (fstab)', 'Annuler aussi le montage automatique (fstab)', 'Auch automatisches Einhängen entfernen (fstab)', 'Annulla anche il montaggio automatico (fstab)'),
    "Apagar TODOS os programas do HD '%s', a pasta %s e o arquivo %s?\nFeche esses programas antes. Não tem volta.":
        ("Delete ALL apps on drive '%s', the folder %s and the file %s?\nClose those apps first. There is no undo.", "¿Borrar TODOS los programas del disco '%s', la carpeta %s y el archivo %s?\nCierra antes esos programas. No se puede deshacer.", "Supprimer TOUTES les applis du disque '%s', le dossier %s et le fichier %s ?\nFermez-les d'abord. Irréversible.", "ALLE Programme auf '%s', den Ordner %s und die Datei %s löschen?\nProgramme vorher schließen. Unwiderruflich.", "Eliminare TUTTI i programmi del disco '%s', la cartella %s e il file %s?\nChiudili prima. Irreversibile."),
    'A pasta %s não foi encontrada (HD desconectado?). Remover só a configuração? Os arquivos no HD continuam lá.':
        ('Folder %s was not found (drive unplugged?). Remove only the configuration? The files stay on the drive.', 'No se encontró la carpeta %s (¿disco desconectado?). ¿Quitar solo la configuración? Los archivos siguen en el disco.', 'Dossier %s introuvable (disque débranché ?). Retirer seulement la configuration ? Les fichiers restent sur le disque.', 'Ordner %s nicht gefunden (Laufwerk getrennt?). Nur Konfiguration entfernen? Die Dateien bleiben erhalten.', 'Cartella %s non trovata (disco scollegato?). Rimuovere solo la configurazione? I file restano sul disco.'),
    'Apagar também as configurações e dados do programa (sem volta)':
        ("Also delete the app's settings and data (no undo)", 'Borrar también la configuración y los datos del programa (sin vuelta atrás)', 'Supprimer aussi les réglages et données (irréversible)', 'Auch Einstellungen und Daten löschen (unwiderruflich)', 'Elimina anche impostazioni e dati (irreversibile)'),
    'Detalhes':
        ('Details', 'Detalles', 'Détails', 'Details', 'Dettagli'),
    'Instale programas em outros HDs':
        ('Install apps on other drives', 'Instala programas en otros discos', "Installez des applis sur d'autres disques", 'Programme auf anderen Laufwerken installieren', 'Installa programmi su altri dischi'),
    'HD já tinha um repositório Flatpak; só foi registrado no sistema.':
        ('The drive already had a Flatpak repository; it was just registered with the system.', 'El disco ya tenía un repositorio Flatpak; solo se registró en el sistema.', 'Le disque avait déjà un dépôt Flatpak ; il a juste été enregistré dans le système.', 'Das Laufwerk hatte bereits ein Flatpak-Repository; es wurde nur im System registriert.', 'Il disco aveva già un repository Flatpak; è stato solo registrato nel sistema.'),
    '4. Instalar arquivo baixado (.flatpak ou .flatpakref)':
        ('4. Install a downloaded file (.flatpak or .flatpakref)', '4. Instalar un archivo descargado (.flatpak o .flatpakref)', '4. Installer un fichier téléchargé (.flatpak ou .flatpakref)', '4. Heruntergeladene Datei installieren (.flatpak oder .flatpakref)', '4. Installa un file scaricato (.flatpak o .flatpakref)'),
    'Arquivo baixado':
        ('Downloaded file', 'Archivo descargado', 'Fichier téléchargé', 'Heruntergeladene Datei', 'File scaricato'),
    'Arquivos Flatpak':
        ('Flatpak files', 'Archivos Flatpak', 'Fichiers Flatpak', 'Flatpak-Dateien', 'File Flatpak'),
    'Instalar arquivo':
        ('Install file', 'Instalar archivo', 'Installer le fichier', 'Datei installieren', 'Installa file'),
    'Escolha um arquivo .flatpak ou .flatpakref baixado do navegador.':
        ('Choose a .flatpak or .flatpakref file downloaded from the browser.', 'Elige un archivo .flatpak o .flatpakref descargado del navegador.', 'Choisissez un fichier .flatpak ou .flatpakref téléchargé depuis le navigateur.', 'Wählen Sie eine vom Browser heruntergeladene .flatpak- oder .flatpakref-Datei.', 'Scegli un file .flatpak o .flatpakref scaricato dal browser.'),
}

def idioma_atual():
    """Idioma escolhido no app; se não houver, o do sistema."""
    try:
        with open(ARQ_IDIOMA) as f:
            salvo = f.read().strip()
        if salvo in IDIOMAS:
            return salvo
    except OSError:
        pass
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        valor = os.environ.get(var)
        if valor:
            return valor[:2] if valor[:2] in IDIOMAS else "en"
    return "en"

IDIOMA = idioma_atual()

ESTILO = b"""
headerbar { background-image: linear-gradient(to right, #1a5fb4, #613583); }
headerbar .title, headerbar .subtitle, headerbar button.titlebutton { color: white; }
.cartao { background-color: @theme_base_color; border: 1px solid @borders;
          border-radius: 12px; padding: 14px; }
.passo { font-weight: bold; font-size: 12pt; }
button, entry { border-radius: 8px; min-height: 30px; }
"""

def tr(texto):
    if IDIOMA == "pt" or texto not in TRADUCOES:
        return texto
    return TRADUCOES[texto][list(IDIOMAS).index(IDIOMA) - 1]

def saida(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""

def instalacoes():
    achadas = {}
    for arq in glob.glob(CONF_DIR + "/*.conf"):
        cp = configparser.ConfigParser(interpolation=None)
        try:
            cp.read(arq)
        except configparser.Error:
            continue
        for sec in cp.sections():
            m = re.match(r'Installation "(.+)"', sec)
            if m:
                achadas[m.group(1)] = cp[sec].get("Path", "")
    return achadas

def na_fstab(p):
    """A partição está no fstab? Na dúvida, responde que sim."""
    try:
        linhas = open("/etc/fstab", encoding="utf-8", errors="replace").readlines()
    except OSError:
        return True
    for linha in linhas:
        campos = linha.split()
        if not campos or campos[0].startswith("#"):
            continue
        tag, igual, valor = campos[0].partition("=")
        if igual:
            if p.get(tag.lower()) == valor.strip("\"'"):
                return True
        elif os.path.realpath(tag) == p["name"]:
            return True
    return False

def arvore(d):
    """O disco e tudo que há dentro dele (partições, volumes LUKS e LVM)."""
    yield d
    for filho in d.get("children") or []:
        yield from arvore(filho)

def particoes_formataveis():
    """Partições de 8 GB ou mais em HDs que o sistema não usa."""
    colunas = "NAME,TYPE,SIZE,FSTYPE,LABEL,UUID,PARTUUID,PARTLABEL,MODEL,SERIAL,TRAN,MOUNTPOINT,RO,PARTTYPE,PARTFLAGS"
    try:
        discos = json.loads(saida(["lsblk", "-J", "-b", "-p", "-o", colunas]))["blockdevices"]
    except (ValueError, KeyError):
        return {}
    achadas = {}
    for d in discos:
        if d.get("type") != "disk" or d.get("tran") not in ("usb", "sata", "ata", "sas", "nvme"):
            continue
        filhos = d.get("children") or []
        # disco interno com boot (EFI, recuperação do Windows ou flag de boot): não tocar
        if d["tran"] != "usb" and any(
                str(x.get("parttype")).lower() in PARTICOES_DE_BOOT or x.get("partflags") == "0x80"
                for x in filhos):
            continue
        if any(x.get("mountpoint") and not x["mountpoint"].startswith(("/media/", "/run/media/", "/mnt/"))
               for x in arvore(d)):
            continue
        for p in filhos or [d]:
            if (p.get("children") or int(p.get("size") or 0) < 8e9
                    or str(p.get("ro")) in ("1", "True")
                    or p.get("fstype") in ("crypto_LUKS", "LVM2_member", "linux_raid_member", "zfs_member", "swap")
                    or na_fstab(p)):
                continue
            achadas[p["name"]] = dict(p, model=d.get("model"), serial=d.get("serial"), tran=d.get("tran"))
    return achadas

def icone(base, app_id):
    """Ícone do catálogo ou do programa instalado; se não houver, um genérico."""
    b, a = glob.escape(base), glob.escape(app_id)
    padroes = ["%s/appstream/*/*/active/icons/%s/%s.png" % (b, t, a) for t in ("128x128", "64x64")]
    padroes += ["%s/exports/share/icons/hicolor/%s/apps/%s.%s" % (b, t, a, ext)
                for t, ext in (("scalable", "svg"), ("*", "png"))]
    for padrao in padroes:
        for caminho in glob.glob(padrao):
            try:
                return GdkPixbuf.Pixbuf.new_from_file_at_size(caminho, 40, 40)
            except GLib.Error:
                continue
    try:
        return Gtk.IconTheme.get_default().load_icon(
            "application-x-executable", 40, Gtk.IconLookupFlags.FORCE_SIZE)
    except GLib.Error:
        return None

def eh_repositorio_flatpak(caminho):
    """Essa pasta já é (ou contém) um repositório Flatpak pronto, feito antes neste PC ou noutro?"""
    try:
        with open(os.path.join(caminho, "repo", "config"), encoding="utf-8", errors="replace") as f:
            return "[core]" in f.read()
    except OSError:
        return False

def flathub_ativo(opcao):
    """True ou False; None se não der para consultar (sem Flatpak ou HD desconectado)."""
    try:
        r = subprocess.run(["flatpak", opcao, "remote-list", "--show-disabled",
                            "--columns=name,options"], capture_output=True, text=True)
    except OSError:
        return None
    if r.returncode:
        return None
    for l in r.stdout.splitlines():
        if l.split("\t")[0].strip() == "flathub":
            return "disabled" not in l
    return False

def montagem_do_app(monte):
    """A linha do fstab desse ponto de montagem tem o formato que o app grava?"""
    try:
        with open("/etc/fstab", errors="replace") as f:
            return any(l.split()[1:4] == [monte, "ext4", "defaults,nofail,x-gvfs-show"] for l in f)
    except OSError:
        return False

class App(Gtk.Window):
    def __init__(self):
        super().__init__(title="Flatpak no HD Externo")
        self.set_default_size(760, 720)
        self.set_icon_name("drive-harddisk")
        self.botoes = []
        css = Gtk.CssProvider()
        css.load_from_data(ESTILO)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        topo = Gtk.HeaderBar(title="Flatpak no HD Externo", show_close_button=True,
                             subtitle=tr("Instale programas em outros HDs"))
        topo.pack_start(Gtk.Image.new_from_icon_name("drive-harddisk", Gtk.IconSize.DND))
        idioma = Gtk.ComboBoxText()
        for codigo, rotulo in IDIOMAS.items():
            idioma.append(codigo, rotulo)
        idioma.set_active_id(IDIOMA)
        idioma.connect("changed", self.trocar_idioma)
        self.botoes.append(idioma)
        topo.pack_end(idioma)
        self.giro = Gtk.Spinner()
        topo.pack_end(self.giro)
        self.set_titlebar(topo)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, border_width=16)
        pagina = Gtk.ScrolledWindow()
        pagina.add(box)
        tudo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        tudo.pack_start(pagina, True, True, 0)
        self.add(tudo)

        c = self.cartao(box)
        self.linha(c, Gtk.Label(label=tr("HD interno ou externo em NTFS ou exFAT?"), xalign=0, wrap=True),
                   self.botao(tr("Formatar HD..."), self.formatar, "edit-clear-all-symbolic", "destructive-action"))

        c = self.cartao(box, tr("1. Preparar um HD (escolha uma pasta dentro dele)"))
        self.pasta = Gtk.FileChooserButton(title=tr("Pasta no HD"),
                                           action=Gtk.FileChooserAction.SELECT_FOLDER)
        self.nome = Gtk.Entry(text="hd2", placeholder_text=tr("Nome (ex.: hd2)"))
        self.linha(c, self.pasta, self.nome,
                   self.botao(tr("Configurar HD"), self.configurar, "list-add-symbolic", "suggested-action"))

        c = self.cartao(box, tr("2. Escolher onde instalar"))
        self.combo = Gtk.ComboBoxText()
        self.combo.connect("changed", lambda *_: (self.limpar(), self.conferir_flathub()))
        self.linha(c, self.combo, self.botao(tr("Desfazer este HD..."), self.desfazer, "edit-undo-symbolic"))
        # só aparece quando o Flathub falta ou está desativado
        self.aviso_flathub = Gtk.Box(spacing=8)
        self.texto_flathub = Gtk.Label(xalign=0, wrap=True)
        ativar = self.botao(tr("Habilitar Flathub"), self.habilitar_flathub,
                            "list-add-symbolic", "suggested-action")
        self.aviso_flathub.pack_start(self.texto_flathub, True, True, 0)
        self.aviso_flathub.pack_start(ativar, False, False, 0)
        self.texto_flathub.show()
        ativar.show()
        self.aviso_flathub.set_no_show_all(True)
        c.pack_start(self.aviso_flathub, False, False, 0)

        c = self.cartao(box, tr("3. Buscar e instalar programas"), True)
        self.busca = Gtk.SearchEntry(placeholder_text=tr("Ex.: vlc, gimp, discord"))
        self.busca.connect("activate", self.buscar)
        self.linha(c, self.busca, self.botao(tr("Buscar"), self.buscar, "system-search-symbolic"),
                   self.botao(tr("Ver instalados"), self.listar, "view-list-symbolic"))
        self.dados = Gtk.ListStore(str, str, GdkPixbuf.Pixbuf)
        self.tabela = Gtk.TreeView(model=self.dados)
        for n, coluna in enumerate((tr("Programa"), "ID")):
            col = Gtk.TreeViewColumn(coluna, Gtk.CellRendererText(), text=n)
            col.set_expand(True)
            self.tabela.append_column(col)
        self.tabela.insert_column(
            Gtk.TreeViewColumn("", Gtk.CellRendererPixbuf(), pixbuf=2), 0)
        lista = self.rolagem(self.tabela)
        lista.set_min_content_height(160)
        c.pack_start(lista, True, True, 0)
        self.linha(c, Gtk.Label(),
                   self.botao(tr("Instalar selecionado"), self.instalar, "list-add-symbolic", "suggested-action"),
                   self.botao(tr("Remover selecionado"), self.remover, "user-trash-symbolic", "destructive-action"))

        c = self.cartao(box, tr("4. Instalar arquivo baixado (.flatpak ou .flatpakref)"))
        self.arquivo = Gtk.FileChooserButton(title=tr("Arquivo baixado"),
                                             action=Gtk.FileChooserAction.OPEN)
        filtro = Gtk.FileFilter()
        filtro.set_name(tr("Arquivos Flatpak"))
        filtro.add_pattern("*.flatpak")
        filtro.add_pattern("*.flatpakref")
        self.arquivo.add_filter(filtro)
        self.linha(c, self.arquivo,
                   self.botao(tr("Instalar arquivo"), self.instalar_arquivo, "document-open-symbolic", "suggested-action"))

        self.log = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        rol = self.rolagem(self.log)
        rol.set_min_content_height(130)
        # fora da área com rolagem: fica sempre à vista
        rodape = self.cartao(tudo, "📋 " + tr("Detalhes"))
        rodape.set_property("margin", 12)
        rodape.pack_start(rol, False, False, 0)
        self.status = Gtk.Label(xalign=0, wrap=True)
        self.status.get_style_context().add_class("passo")
        rodape.pack_start(self.status, False, False, 0)
        self.atualizar_combo()
        self.conferir_flathub()

    def trocar_idioma(self, combo):
        try:
            os.makedirs(os.path.dirname(ARQ_IDIOMA), exist_ok=True)
            with open(ARQ_IDIOMA, "w") as f:
                f.write(combo.get_active_id())
        except OSError as e:
            return self.aviso(str(e))
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)])

    def titulo(self, texto):
        r = Gtk.Label(label=texto, xalign=0, wrap=True)
        r.get_style_context().add_class("passo")
        return r

    def cartao(self, box, titulo=None, expandir=False):
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        c.get_style_context().add_class("cartao")
        if titulo:
            c.pack_start(self.titulo(titulo), False, False, 0)
        box.pack_start(c, expandir, expandir, 0)
        return c

    def linha(self, box, *itens):
        h = Gtk.Box(spacing=8)
        for n, item in enumerate(itens):
            h.pack_start(item, n == 0, n == 0, 0)
        box.pack_start(h, False, False, 0)

    def botao(self, texto, acao, icone, estilo=None):
        b = Gtk.Button(label=texto, always_show_image=True,
                       image=Gtk.Image.new_from_icon_name(icone, Gtk.IconSize.BUTTON))
        if estilo:
            b.get_style_context().add_class(estilo)
        b.connect("clicked", acao)
        self.botoes.append(b)
        return b

    def rolagem(self, w):
        r = Gtk.ScrolledWindow(shadow_type=Gtk.ShadowType.IN)
        r.add(w)
        return r

    def aviso(self, texto, pergunta=False):
        d = Gtk.MessageDialog(transient_for=self, modal=True,
                              message_type=Gtk.MessageType.WARNING,
                              buttons=Gtk.ButtonsType.YES_NO if pergunta else Gtk.ButtonsType.OK,
                              text=texto)
        r = d.run()
        d.destroy()
        return r == Gtk.ResponseType.YES

    def escrever(self, texto):
        buf = self.log.get_buffer()
        buf.insert(buf.get_end_iter(), texto)
        self.log.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0)

    def rodar(self, comandos, depois=None, sempre=None):
        """Executa os comandos em segundo plano; para no primeiro erro."""
        for b in self.botoes:
            b.set_sensitive(False)
        self.combo.set_sensitive(False)
        self.giro.start()
        self.status.set_text("")

        def trabalho():
            ok, texto = True, ""
            for cmd in comandos:
                GLib.idle_add(self.escrever, tr("\nExecutando: %s...\n") % " ".join(cmd[:3]))
                try:
                    p = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT, text=True, errors="replace")
                    for l in p.stdout:
                        texto += l
                        GLib.idle_add(self.escrever, l)
                    ok = p.wait() == 0
                except OSError as e:
                    ok = False
                    GLib.idle_add(self.escrever, str(e) + "\n")
                if not ok:
                    break
            GLib.idle_add(fim, ok, texto)

        def fim(ok, texto):
            for b in self.botoes:
                b.set_sensitive(True)
            self.combo.set_sensitive(True)
            self.giro.stop()
            self.status.set_text((tr("\n✔ Concluído\n") if ok else
                                  tr("\n✘ Falhou (veja a mensagem acima)\n")).strip())
            self.escrever(tr("\n✔ Concluído\n") if ok else tr("\n✘ Falhou (veja a mensagem acima)\n"))
            if sempre:
                sempre()
            if ok and depois:
                depois(texto)

        threading.Thread(target=trabalho, daemon=True).start()

    def atualizar_combo(self, escolher=None):
        self.combo.remove_all()
        for nome, caminho in sorted(instalacoes().items()):
            self.combo.append(nome, "%s  —  %s" % (nome, caminho))
        if escolher:
            self.combo.set_active_id(escolher)
        else:
            self.combo.set_active(0)

    def limpar(self):
        if hasattr(self, "dados"):
            self.dados.clear()

    def flatpak(self, *args):
        nome = self.combo.get_active_id()
        if not nome:
            self.aviso(tr("Primeiro configure ou escolha um HD."))
            return None
        if self.hd_ausente(nome):
            return None
        return ["flatpak", "--installation=" + nome, *args]

    def hd_ausente(self, nome):
        pasta = instalacoes().get(nome, "")
        if os.path.isdir(pasta):
            return False
        self.aviso(tr("O HD não está conectado (a pasta %s não existe).") % pasta)
        return True

    def formatar(self, *_):
        partes = particoes_formataveis()
        if not partes:
            return self.aviso(tr("Nenhuma partição disponível. Discos do sistema, com boot "
                              "ou configurados no fstab ficam de fora."))
        d = Gtk.Dialog(title=tr("Formatar HD"), transient_for=self, modal=True)
        d.add_buttons(tr("Cancelar"), Gtk.ResponseType.CANCEL, tr("Apagar e formatar"), Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        d.set_response_sensitive(Gtk.ResponseType.OK, False)
        combo = Gtk.ComboBoxText()
        for dev, p in partes.items():
            combo.append(dev, "%s | %s | %.0f GB | %s | %s | %s" % (
                "USB" if p["tran"] == "usb" else tr("INTERNO"), p.get("model") or "HD", int(p["size"]) / 1e9, p.get("label") or tr("sem nome"),
                p.get("fstype") or tr("sem formato"), dev))
        nome = Gtk.Entry(text="hdflatpak", max_length=16)
        confirma = Gtk.Entry(placeholder_text=tr("Digite APAGAR para liberar o botão"))

        def validar(*_):
            d.set_response_sensitive(Gtk.ResponseType.OK, combo.get_active_id() is not None
                                     and confirma.get_text() == tr("APAGAR"))
        combo.connect("changed", validar)
        confirma.connect("changed", validar)

        area = d.get_content_area()
        area.set_spacing(8)
        area.set_border_width(12)
        for w in (Gtk.Label(label=tr("TUDO na partição escolhida será APAGADO, sem volta.\n"
                                  "Faça backup antes. Se usa Windows, confira que não é o disco dele.\nEscolha a partição:"), xalign=0),
                  combo, Gtk.Label(label=tr("Nome do HD (sem espaços):"), xalign=0), nome, confirma):
            area.add(w)
        d.show_all()
        resposta = d.run()
        dev, rotulo = combo.get_active_id(), nome.get_text().strip()
        d.destroy()
        if resposta != Gtk.ResponseType.OK:
            return
        ponto = "/mnt/" + rotulo
        if (not re.fullmatch(r"[A-Za-z0-9_-]{1,16}", rotulo) or os.path.ismount(ponto)
                or (os.path.exists(ponto) and (not os.path.isdir(ponto) or os.listdir(ponto)))
                or saida(["findmnt", "--fstab", "-n", "--mountpoint", ponto])):
            return self.aviso(tr("Nome inválido ou já em uso. Escolha outro, sem espaços nem acentos."))
        if particoes_formataveis().get(dev) != partes[dev]:
            return self.aviso(tr("Os discos mudaram. Abra a formatação novamente."))
        script = r"""set -e
if findmnt -rn -S "$1" >/dev/null; then umount -A "$1"; fi
mkfs.ext4 -F -L "$2" "$1"
uuid=$(blkid -p -o value -s UUID "$1")
test -n "$uuid"
mkdir -p "$3"
cp /etc/fstab /etc/fstab.flatpak-hd.bak
printf '\nUUID=%s %s ext4 defaults,nofail,x-gvfs-show 0 2\n' "$uuid" "$3" >> /etc/fstab
systemctl daemon-reload 2>/dev/null || true
mount "$3"
chown "$4" "$3"
"""
        cmd = ["pkexec", "sh", "-c", script, "sh", dev, rotulo, ponto,
               "%d:%d" % (os.getuid(), os.getgid())]

        def pronto(_):
            self.pasta.set_filename(ponto)
            self.aviso(tr("HD formatado e montado em %s. Agora clique em Configurar HD.") % ponto)
        self.rodar([cmd], pronto)

    def alvo_flathub(self):
        nome = self.combo.get_active_id()
        return "--installation=" + nome if nome else "--system"

    def conferir_flathub(self):
        nome = self.combo.get_active_id()
        ausente = nome and not os.path.isdir(instalacoes().get(nome, ""))
        falta = not ausente and flathub_ativo(self.alvo_flathub()) is False
        self.texto_flathub.set_text(
            tr("O Flathub não está habilitado neste HD.") if self.combo.get_active_id()
            else tr("O Flathub não está habilitado no sistema."))
        self.aviso_flathub.set_visible(falta)

    def habilitar_flathub(self, *_):
        script = ('flatpak "$1" remote-add --if-not-exists flathub "$2" && '
                  'flatpak "$1" remote-modify --enable flathub && '
                  '{ flatpak "$1" update --appstream || true; }')
        self.rodar([["pkexec", "sh", "-c", script, "sh", self.alvo_flathub(), FLATHUB]],
                   lambda _: self.conferir_flathub())

    def configurar(self, *_):
        base, nome = self.pasta.get_filename(), self.nome.get_text().strip()
        if not base or not re.fullmatch(r"[A-Za-z0-9_-]+", nome):
            return self.aviso(tr("Escolha uma pasta e use um nome sem espaços ou acentos."))
        fs = saida(["findmnt", "-n", "-o", "FSTYPE", "-T", base])
        if fs not in ("ext4", "btrfs", "xfs"):
            return self.aviso(tr("Esse HD usa '%s'. É preciso ext4, btrfs ou xfs.") % fs)
        monte = saida(["findmnt", "-n", "-o", "TARGET", "-T", base])
        if monte == "/":
            if not self.aviso(tr("Essa pasta está no disco do sistema, não em outro HD. Continuar?"), True):
                return
        elif not saida(["findmnt", "--fstab", "-n", "--mountpoint", monte]):
            if not self.aviso(tr("Esse HD não está no fstab e pode não montar ao ligar o PC. "
                              "Ative a montagem automática no app 'Discos'. Continuar?"), True):
                return
        opcoes = saida(["findmnt", "--fstab", "-n", "-o", "OPTIONS", "--mountpoint", monte])
        if monte != "/" and opcoes and "nofail" not in opcoes.split(","):
            if not self.aviso(tr("Este HD está no fstab sem a opção 'nofail'. Com ele desconectado, "
                              "o PC pode não iniciar normalmente. Continuar?"), True):
                return
        destino = os.path.join(base, "flatpak-" + nome)
        if (nome in ("default", "system", "user")
                or instalacoes().get(nome) not in (None, destino)):
            return self.aviso(tr("Esse nome já está em uso."))
        conf = ('[Installation "%s"]\nPath=%s\nDisplayName=%s\nStorageType=harddisk\n'
                % (nome, destino, nome))
        criar = ["pkexec", "sh", "-c",
                 'mkdir -p "$1" "$2" && printf %s "$3" > "$4"', "sh",
                 CONF_DIR, destino, conf, "%s/%s.conf" % (CONF_DIR, nome)]
        if eh_repositorio_flatpak(destino):
            # já existe um repositório Flatpak pronto nessa pasta: só registra, sem recriar nada
            self.rodar([criar], lambda _: (
                self.atualizar_combo(nome),
                self.aviso(tr("HD já tinha um repositório Flatpak; só foi registrado no sistema."))))
            return
        repo = ["flatpak", "--installation=" + nome, "remote-add",
                "--if-not-exists", "flathub", FLATHUB]
        indice = ["flatpak", "--installation=" + nome, "update", "--appstream"]
        self.rodar([criar, repo, indice], sempre=lambda: self.atualizar_combo(
            nome if nome in instalacoes() else None))

    def preencher(self, texto):
        self.dados.clear()
        base = instalacoes().get(self.combo.get_active_id(), "")
        for l in texto.splitlines():
            partes = l.split("\t")
            if len(partes) >= 2:
                self.dados.append([partes[0], partes[1], icone(base, partes[1])])

    def buscar(self, *_):
        termo = self.busca.get_text().strip()
        cmd = self.flatpak("search", "--columns=name,application", "--", termo)
        if cmd and termo and self.botoes[0].get_sensitive():
            self.rodar([cmd], self.preencher)

    def listar(self, *_):
        cmd = self.flatpak("list", "--app", "--columns=name,application")
        if cmd:
            self.rodar([cmd], self.preencher)

    def selecionado(self):
        modelo, it = self.tabela.get_selection().get_selected()
        return modelo[it][1] if it else None

    def instalar(self, *_):
        app = self.selecionado()
        if not app:
            return self.aviso(tr("Selecione um programa na lista primeiro."))
        cmd = app and self.flatpak("install", "-y", "--noninteractive", "flathub", app)
        if cmd:
            self.rodar([cmd], lambda _: self.aviso(
                tr("Instalado! Se o ícone não aparecer no menu, saia da sessão e entre de novo.")))

    def instalar_arquivo(self, *_):
        """Instala um .flatpak (pacote completo) ou .flatpakref baixado pelo navegador."""
        caminho = self.arquivo.get_filename()
        if not caminho or not caminho.lower().endswith((".flatpak", ".flatpakref")):
            return self.aviso(tr("Escolha um arquivo .flatpak ou .flatpakref baixado do navegador."))
        nome = self.combo.get_active_id()
        if not nome:
            return self.aviso(tr("Primeiro configure ou escolha um HD."))
        if self.hd_ausente(nome):
            return
        # cadastrar repositório exige administrador, por isso usa pkexec
        instalar = ["pkexec", "flatpak", "--installation=" + nome, "install", "-y",
                    "--noninteractive", caminho]
        self.rodar([instalar], lambda _: self.aviso(
            tr("Instalado! Se o ícone não aparecer no menu, saia da sessão e entre de novo.")))

    def remover(self, *_):
        app = self.selecionado()
        if not app:
            return self.aviso(tr("Selecione um programa na lista primeiro."))
        cmd = app and self.flatpak("uninstall", "-y", "--noninteractive", app)
        if not cmd:
            return
        ok, apagar = self.confirmar(tr("Remover %s deste HD?") % app,
                                    tr("Apagar também as configurações e dados do programa (sem volta)"))
        if ok:
            if apagar:
                cmd.insert(-1, "--delete-data")
            self.rodar([cmd], lambda _: self.limpar())

    def confirmar(self, texto, opcao=None, marcada=False):
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.WARNING,
                              buttons=Gtk.ButtonsType.OK_CANCEL, text=texto)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        caixa = None
        if opcao:
            caixa = Gtk.CheckButton(label=opcao, active=marcada)
            d.get_message_area().add(caixa)
            caixa.show()
        ok = d.run() == Gtk.ResponseType.OK
        extra = bool(caixa and caixa.get_active())
        d.destroy()
        return ok, extra

    def desfazer(self, *_):
        nome = self.combo.get_active_id()
        caminho = instalacoes().get(nome, "")
        conf = "%s/%s.conf" % (CONF_DIR, nome)
        # só apaga pastas com o formato criado por este app
        if (not nome or not re.fullmatch(r"[A-Za-z0-9_-]+", nome) or not os.path.isfile(conf)
                or not os.path.isabs(caminho) or os.path.basename(caminho) != "flatpak-" + nome
                or os.path.islink(caminho)):
            return self.aviso(tr("Escolha um HD que foi configurado por este app."))
        existe = os.path.isdir(caminho)
        monte = saida(["findmnt", "-n", "-o", "TARGET", "-T", caminho]) if existe else ""
        outros = any(c.startswith(monte + "/") for n, c in instalacoes().items() if n != nome)
        opcao = None
        if monte.startswith("/mnt/") and not outros and montagem_do_app(monte):
            opcao = tr("Desfazer também a montagem automática (fstab)")
        if existe:
            texto = (tr("Apagar TODOS os programas do HD '%s', a pasta %s e o arquivo %s?\n"
                     "Feche esses programas antes. Não tem volta.") % (nome, caminho, conf))
        else:
            texto = (tr("A pasta %s não foi encontrada (HD desconectado?). Remover só a configuração? "
                     "Os arquivos no HD continuam lá.") % caminho)
        ok, fstab = self.confirmar(texto, opcao, True)
        if not ok:
            return
        script = r"""set -e
[ -z "$1" ] || rm -rf --one-file-system -- "$1"
if [ -n "$3" ]; then
  cp /etc/fstab /etc/fstab.flatpak-hd.bak
  awk -v m="$3" '!($2 == m && $3 == "ext4" && $4 == "defaults,nofail,x-gvfs-show")' /etc/fstab.flatpak-hd.bak > /etc/fstab
  systemctl daemon-reload 2>/dev/null || true
fi
rm -f -- "$2"
"""
        cmd = ["pkexec", "sh", "-c", script, "sh", caminho if existe else "", conf,
               monte if fstab else ""]
        self.rodar([cmd], lambda _: (self.atualizar_combo(), self.limpar()))

if __name__ == "__main__":
    janela = App()
    janela.connect("destroy", Gtk.main_quit)
    janela.show_all()
    faltando = [p for p in ("flatpak", "pkexec", "findmnt") if not shutil.which(p)]
    if faltando:
        janela.aviso(tr("Instale primeiro: ") + ", ".join(faltando))
    Gtk.main()
