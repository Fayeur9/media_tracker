import getpass
import os

import pymysql
from dotenv import load_dotenv

from models import (
    User,
    Media,
    Genre,
    MediaGenre,
    Watchlist,
    Friendship,
    Recommendation,
    ActivityLog,
    db,
    create_tables,
)

load_dotenv()


# ---------------------------------------------------------------------------
# Couleurs ANSI
# ---------------------------------------------------------------------------

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"


# ---------------------------------------------------------------------------
# Helpers d'affichage
# ---------------------------------------------------------------------------

def clear_screen():
    """Efface le terminal."""
    os.system("cls" if os.name == "nt" else "clear")


def print_header(title, context=None):
    """Efface l'écran, affiche le header et un contexte optionnel."""
    clear_screen()
    print(f"{CYAN}{BOLD}{'=' * 50}")
    print(f"  {title}")
    print(f"{'=' * 50}{RESET}")
    if context:
        print(f"  {DIM}{context}{RESET}")
        print(f"{DIM}{'-' * 50}{RESET}")


def pause():
    """Attend que l'utilisateur appuie sur Entrée."""
    input(f"\n{DIM}Appuyez sur Entrée pour continuer...{RESET}")


def print_success(message):
    """Affiche un message de succès en vert."""
    print(f"\n{GREEN}{BOLD}{message}{RESET}")


def print_error(message):
    """Affiche un message d'erreur en rouge."""
    print(f"\n{RED}{BOLD}{message}{RESET}")


def print_info(message):
    """Affiche un message d'info en bleu."""
    print(f"{BLUE}{message}{RESET}")


def print_menu_option(number, label):
    """Affiche une option de menu avec le numéro en couleur."""
    print(f"  {CYAN}{BOLD}{number}.{RESET} {label}")


def print_menu_option_letter(letter, label):
    """Affiche une option de menu avec une lettre en couleur."""
    print(f"  {CYAN}{BOLD}{letter}.{RESET} {label}")


def input_choice(prompt, valid_range, default=None):
    """Demande un choix numérique dans un intervalle donné. Entrée vide = default."""
    while True:
        raw = input(f"{YELLOW}{prompt}{RESET}").strip()
        if raw == "" and default is not None:
            return default
        try:
            choice = int(raw)
            if choice in valid_range:
                return choice
            print_error(f"Choix invalide. Entrez un nombre entre {min(valid_range)} et {max(valid_range)}.")
        except ValueError:
            print_error("Veuillez entrer un nombre valide.")


def input_optional(prompt):
    """Retourne la valeur saisie ou None si vide."""
    val = input(f"{YELLOW}{prompt}{RESET}").strip()
    return val if val else None


def confirm(message):
    """Demande confirmation oui/non."""
    while True:
        rep = input(f"{YELLOW}{message} (o/n) : {RESET}").strip().lower()
        if rep in ("o", "oui"):
            return True
        if rep in ("n", "non"):
            return False
        print_error("Répondez par 'o' ou 'n'.")


def format_watchlist_entry(entry, index=None):
    """Formate une entrée watchlist pour l'affichage."""
    media = entry.media
    tlabel = dict(Media.TYPE_CHOICES).get(media.media_type, media.media_type)
    status_label = dict(Watchlist.STATUS_CHOICES).get(entry.status, entry.status)
    year_str = str(media.year) if media.year else "N/A"
    rating_str = f"{YELLOW}★ {entry.rating}/10{RESET}" if entry.rating else f"{DIM}Non noté{RESET}"
    progress_str = f"{entry.progress}/{media.episodes} ep." if media.episodes > 1 else ""

    line = f"{BOLD}{media.title}{RESET} - {DIM}{tlabel} ({year_str}){RESET} - {rating_str} - {status_label}"
    if progress_str:
        line += f" {DIM}({progress_str}){RESET}"

    prefix = f"  {CYAN}{index}.{RESET} " if index is not None else "  "
    return f"{prefix}{line}"


_EMPTY = "@@EMPTY@@"


def format_relative_date(dt):
    """Formate une date en relatif : 'à l'instant', 'il y a Xh', 'hier', 'il y a Xj'."""
    import datetime
    now = datetime.datetime.now()
    diff = now - dt
    seconds = diff.total_seconds()
    if seconds < 3600:
        minutes = int(seconds // 60)
        return f"il y a {minutes}min" if minutes > 0 else "à l'instant"
    if seconds < 86400:
        return f"il y a {int(seconds // 3600)}h"
    if seconds < 86400 * 2:
        return "hier"
    return f"il y a {int(seconds // 86400)}j"


def format_activity_event(entry):
    """Formate une entrée d'activité pour l'affichage."""
    username = entry.user.username
    media_title = entry.media.title if entry.media else "?"
    details = entry.details or ""
    date_str = format_relative_date(entry.created_at)

    event_map = {
        "add_to_list": f"{BOLD}{username}{RESET} a ajouté {CYAN}{media_title}{RESET} à sa liste",
        "status_change": f"{BOLD}{username}{RESET} a mis à jour {CYAN}{media_title}{RESET} - {details}",
        "rating": f"{BOLD}{username}{RESET} a noté {CYAN}{media_title}{RESET} - {YELLOW}{details}{RESET}",
        "progress": f"{BOLD}{username}{RESET} a progressé sur {CYAN}{media_title}{RESET} ({details})",
        "remove_from_list": f"{BOLD}{username}{RESET} a retiré {CYAN}{media_title}{RESET} de sa liste",
        "recommendation": f"{BOLD}{username}{RESET} a recommandé {CYAN}{media_title}{RESET} ({details})",
    }
    text = event_map.get(entry.event_type, f"{username} - {entry.event_type}")
    return f"  {text} {DIM}({date_str}){RESET}"


def select_media_from_list(medias, prompt="Choisissez un média"):
    """Affiche une liste de médias numérotés. Retourne _EMPTY si vide, None si annulé."""
    media_list = list(medias)
    if not media_list:
        print_info("  Aucun média trouvé.")
        return _EMPTY
    for i, m in enumerate(media_list, 1):
        print(f"  {CYAN}{i}.{RESET} {m}")
    print(f"  {DIM}0. Annuler{RESET}")
    choice = input_choice(f"{prompt} : ", range(0, len(media_list) + 1))
    if choice == 0:
        return None
    return media_list[choice - 1]


def select_watchlist_entry(entries, prompt="Choisissez une entrée"):
    """Affiche une liste d'entrées watchlist numérotées. Retourne _EMPTY si vide, None si annulé."""
    entry_list = list(entries)
    if not entry_list:
        print_info("  Aucune entrée trouvée.")
        return _EMPTY
    for i, e in enumerate(entry_list, 1):
        print(format_watchlist_entry(e, i))
    print(f"  {DIM}0. Annuler{RESET}")
    choice = input_choice(f"{prompt} : ", range(0, len(entry_list) + 1))
    if choice == 0:
        return None
    return entry_list[choice - 1]


def select_media_type():
    """Demande le type de média."""
    print_menu_option(1, "Film")
    print_menu_option(2, "Série")
    print_menu_option(3, "Anime")
    choice = input_choice("Type : ", range(1, 4))
    return ["movie", "series", "anime"][choice - 1]


def type_label(media_type):
    """Retourne le label français d'un type de média."""
    return dict(Media.TYPE_CHOICES).get(media_type, media_type)


# ---------------------------------------------------------------------------
# Menu Authentification
# ---------------------------------------------------------------------------

def menu_auth():
    """Menu de connexion / inscription."""
    while True:
        print_header("MEDIATRACKER")
        print()
        print_menu_option(1, "Connexion")
        print_menu_option(2, "Inscription")
        print_menu_option(3, "Quitter")
        choice = input_choice("Votre choix : ", range(1, 4))

        if choice == 1:
            user = menu_login()
            if user:
                return user
        elif choice == 2:
            user = menu_register()
            if user:
                return user
        elif choice == 3:
            clear_screen()
            print(f"{DIM}Au revoir !{RESET}")
            return None


def menu_login():
    """Connexion utilisateur."""
    print_header("MEDIATRACKER > CONNEXION")
    print()
    username = input(f"{YELLOW}Nom d'utilisateur : {RESET}").strip()
    password = getpass.getpass(f"{YELLOW}Mot de passe : {RESET}").strip()
    user = User.authenticate(username, password)
    if user:
        print_success(f"Bienvenue {user.username} !")
        return user
    print_error("Identifiants incorrects.")
    pause()
    return None


def menu_register():
    """Inscription utilisateur."""
    print_header("MEDIATRACKER > INSCRIPTION")
    print()
    while True:
        username = input(f"{YELLOW}Nom d'utilisateur : {RESET}").strip()
        if not username:
            print_error("Le nom d'utilisateur ne peut pas être vide.")
            continue
        if User.get_or_none((User.username == username) & (User.is_deleted == False)):
            print_error("Ce nom d'utilisateur est déjà pris.")
            continue
        break

    while True:
        email = input(f"{YELLOW}Email : {RESET}").strip()
        if not email or "@" not in email:
            print_error("Email invalide.")
            continue
        if User.get_or_none((User.email == email) & (User.is_deleted == False)):
            print_error("Cet email est déjà utilisé.")
            continue
        break

    while True:
        password = getpass.getpass(f"{YELLOW}Mot de passe : {RESET}").strip()
        if len(password) < 8:
            print_error("Le mot de passe doit contenir au moins 8 caractères.")
            continue
        break

    try:
        user = User.register(username, email, password)
        print_success(f"Compte créé ! Votre code ami : {user.friend_code}")
        pause()
        return user
    except Exception as e:
        print_error(f"Erreur lors de l'inscription : {e}")
        pause()
        return None


# ---------------------------------------------------------------------------
# Menu Principal
# ---------------------------------------------------------------------------

def menu_principal(user):
    """Menu principal après connexion."""
    while True:
        print_header("MENU PRINCIPAL", f"Connecté : {user.username} ({user.friend_code})")
        print()
        print_menu_option(1, "Catalogue")
        print_menu_option(2, "Ma liste")
        print_menu_option(3, "Mes tops")
        print_menu_option(4, "Amis")
        print_menu_option(5, "Statistiques")
        print_menu_option(6, "Fil d'actualité")
        print_menu_option(7, "Mon profil")
        print_menu_option(8, "Déconnexion")
        choice = input_choice("Votre choix : ", range(1, 9))

        if choice == 1:
            menu_catalogue(user)
        elif choice == 2:
            menu_ma_liste(user)
        elif choice == 3:
            menu_tops(user)
        elif choice == 4:
            menu_amis(user)
        elif choice == 5:
            menu_stats(user)
        elif choice == 6:
            menu_fil_actualite(user)
        elif choice == 7:
            result = menu_profil(user)
            if result == "ACCOUNT_DELETED":
                return
        elif choice == 8:
            return


# ---------------------------------------------------------------------------
# 1. Catalogue
# ---------------------------------------------------------------------------

def menu_catalogue(user):
    """Sous-menu Catalogue."""
    while True:
        print_header("CATALOGUE")
        print()
        print_menu_option(1, "Rechercher un média")
        print_menu_option(2, "Ajouter un média au catalogue")
        print_menu_option(3, "Modifier un média")
        print_menu_option(4, "Supprimer un média")
        print_menu_option(5, "Gérer les genres")
        print_menu_option(6, "Retour")
        choice = input_choice("Votre choix : ", range(1, 7))

        if choice == 1:
            menu_recherche()
        elif choice == 2:
            menu_ajouter_media()
        elif choice == 3:
            menu_modifier_media()
        elif choice == 4:
            menu_supprimer_media()
        elif choice == 5:
            menu_genres()
        elif choice == 6:
            return


def menu_recherche():
    """Recherche multi-critères dans le catalogue."""
    print_header("CATALOGUE > RECHERCHE")
    print()
    title = input_optional("Titre (ou vide) : ")

    print(f"\n{BOLD}Type :{RESET}")
    print_menu_option(1, "Film")
    print_menu_option(2, "Série")
    print_menu_option(3, "Anime")
    type_choice = input_choice("Type (Entrée = Tous) : ", range(0, 4), default=0)
    media_type = None
    if type_choice > 0:
        media_type = ["movie", "series", "anime"][type_choice - 1]

    genre_name = input_optional("Genre (ou vide) : ")
    year_str = input_optional("Année (ou vide) : ")
    year = int(year_str) if year_str and year_str.isdigit() else None

    # Recap des critères
    recap_parts = []
    if title:
        recap_parts.append(f"Titre: {title}")
    if media_type:
        recap_parts.append(f"Type: {type_label(media_type)}")
    if genre_name:
        recap_parts.append(f"Genre: {genre_name}")
    if year:
        recap_parts.append(f"Année: {year}")
    recap = " | ".join(recap_parts) if recap_parts else "Aucun filtre"

    results = Media.search(title=title, media_type=media_type, genre=genre_name, year=year)
    result_list = list(results)

    print_header("CATALOGUE > RÉSULTATS", recap)
    if not result_list:
        print_info("\n  Aucun résultat.")
    else:
        print(f"\n  {GREEN}{len(result_list)} résultat(s) :{RESET}\n")
        for i, m in enumerate(result_list, 1):
            genres = ", ".join(str(g) for g in m.get_genres())
            avg = m.get_average_rating()
            avg_str = f"{YELLOW}★ {avg}/10{RESET}" if avg else f"{DIM}Pas de note{RESET}"
            print(f"  {CYAN}{i}.{RESET} {BOLD}{m}{RESET} - {DIM}[{genres}]{RESET} - {avg_str}")
    pause()


def menu_ajouter_media():
    """Ajoute un média au catalogue."""
    print_header("CATALOGUE > AJOUTER UN MÉDIA")
    print()
    while True:
        title = input(f"{YELLOW}Titre : {RESET}").strip()
        if title:
            break
        print_error("Le titre ne peut pas être vide.")

    media_type = select_media_type()
    year_str = input_optional("Année (ou vide) : ")
    year = int(year_str) if year_str and year_str.isdigit() else None

    episodes = 1
    if media_type in ("series", "anime"):
        ep_str = input(f"{YELLOW}Nombre d'épisodes : {RESET}").strip()
        if ep_str.isdigit() and int(ep_str) > 0:
            episodes = int(ep_str)

    synopsis = input_optional("Synopsis (ou vide) : ")

    try:
        media = Media.create(
            title=title,
            media_type=media_type,
            year=year,
            episodes=episodes,
            synopsis=synopsis,
        )

        # Genres
        genres_available = list(Genre.active())
        if genres_available:
            print(f"\n{BOLD}Genres disponibles :{RESET}")
            for i, g in enumerate(genres_available, 1):
                print(f"  {CYAN}{i}.{RESET} {g.name}")
            genre_input = input(f"{YELLOW}Numéros des genres (séparés par des virgules, ou vide) : {RESET}").strip()
            if genre_input:
                selected = []
                for num in genre_input.split(","):
                    num = num.strip()
                    if num.isdigit() and 1 <= int(num) <= len(genres_available):
                        selected.append(genres_available[int(num) - 1])
                if selected:
                    media.set_genres(selected)

        print_success(f"Média '{media}' ajouté avec succès !")
    except Exception as e:
        print_error(f"Erreur : {e}")
    pause()


def menu_modifier_media():
    """Modifie un média existant."""
    while True:
        print_header("CATALOGUE > MODIFIER UN MÉDIA")
        print()
        title_search = input(f"{YELLOW}Rechercher le média à modifier (titre) : {RESET}").strip()
        if not title_search:
            return
        results = Media.search(title=title_search)
        media = select_media_from_list(results, "Sélectionnez le média à modifier")
        if media is _EMPTY:
            pause()
            continue
        if media is None:
            continue

        print_header("CATALOGUE > MODIFIER UN MÉDIA", f"Média : {media}")
        print()
        new_title = input_optional(f"Nouveau titre (actuel: {media.title}, vide pour garder) : ")
        if new_title:
            media.title = new_title

        new_year = input_optional(f"Nouvelle année (actuel: {media.year}, vide pour garder) : ")
        if new_year and new_year.isdigit():
            media.year = int(new_year)

        if media.media_type in ("series", "anime"):
            new_ep = input_optional(f"Nb épisodes (actuel: {media.episodes}, vide pour garder) : ")
            if new_ep and new_ep.isdigit():
                media.episodes = int(new_ep)

        new_synopsis = input_optional("Synopsis (vide pour garder) : ")
        if new_synopsis:
            media.synopsis = new_synopsis

        try:
            media.save()
            print_success(f"Média modifié : {media}")
        except Exception as e:
            print_error(f"Erreur : {e}")
        pause()
        return


def menu_supprimer_media():
    """Supprime un média du catalogue."""
    while True:
        print_header("CATALOGUE > SUPPRIMER UN MÉDIA")
        print()
        title_search = input(f"{YELLOW}Rechercher le média à supprimer (titre) : {RESET}").strip()
        if not title_search:
            return
        results = Media.search(title=title_search)
        media = select_media_from_list(results, "Sélectionnez le média à supprimer")
        if media is _EMPTY:
            pause()
            continue
        if media is None:
            continue
        if confirm(f"Supprimer '{media}' définitivement ?"):
            media.soft_delete_cascade()
            print_success("Média supprimé.")
        else:
            print_info("\n  Suppression annulée.")
        pause()
        return


def menu_genres():
    """Gestion des genres."""
    while True:
        print_header("CATALOGUE > GESTION DES GENRES")
        genres = list(Genre.active().order_by(Genre.name))
        print()
        for i, g in enumerate(genres, 1):
            print(f"  {CYAN}{i}.{RESET} {g.name}")
        print()
        print_menu_option_letter("A", "Ajouter un genre")
        print_menu_option_letter("S", "Supprimer un genre")
        print_menu_option_letter("R", "Retour")
        choice = input(f"{YELLOW}Votre choix : {RESET}").strip().upper()
        if choice == "A":
            name = input(f"{YELLOW}Nom du genre : {RESET}").strip()
            if name:
                try:
                    existing = Genre.get_or_none(Genre.name == name)
                    if existing and existing.is_deleted:
                        existing.is_deleted = False
                        existing.save()
                        print_success(f"Genre '{name}' restauré.")
                    elif existing:
                        print_error("Ce genre existe déjà.")
                    else:
                        Genre.create(name=name)
                        print_success(f"Genre '{name}' ajouté.")
                except Exception:
                    print_error("Erreur lors de l'ajout du genre.")
            pause()
        elif choice == "S":
            if not genres:
                print_info("  Aucun genre à supprimer.")
                pause()
                continue
            idx = input_choice("Numéro du genre à supprimer : ", range(1, len(genres) + 1))
            genre = genres[idx - 1]
            if confirm(f"Supprimer le genre '{genre.name}' ?"):
                genre.soft_delete()
                MediaGenre.update(is_deleted=True).where(
                    (MediaGenre.genre == genre) & (MediaGenre.is_deleted == False)
                ).execute()
                print_success("Genre supprimé.")
            else:
                print_info("\n  Annulé.")
            pause()
        elif choice == "R":
            return


# ---------------------------------------------------------------------------
# 2. Ma Liste
# ---------------------------------------------------------------------------

def menu_ma_liste(user):
    """Sous-menu Ma Liste."""
    while True:
        print_header("MA LISTE")
        print()
        print_menu_option(1, "Voir ma liste")
        print_menu_option(2, "Ajouter un média à ma liste")
        print_menu_option(3, "Changer le statut d'un média")
        print_menu_option(4, "Noter un média (1-10)")
        print_menu_option(5, "Mettre à jour ma progression")
        print_menu_option(6, "Retirer un média de ma liste")
        print_menu_option(7, "Retour")
        choice = input_choice("Votre choix : ", range(1, 8))

        if choice == 1:
            voir_ma_liste(user)
        elif choice == 2:
            ajouter_a_liste(user)
        elif choice == 3:
            changer_statut(user)
        elif choice == 4:
            noter_media(user)
        elif choice == 5:
            maj_progression(user)
        elif choice == 6:
            retirer_de_liste(user)
        elif choice == 7:
            return


def voir_ma_liste(user):
    """Affiche la liste avec filtres optionnels."""
    print_header("MA LISTE > VOIR")
    print()
    print(f"{BOLD}Filtrer par statut :{RESET}")
    for i, (key, label) in enumerate(Watchlist.STATUS_CHOICES, 1):
        print_menu_option(i, label)
    status_choice = input_choice("Statut (Entrée = Tous) : ", range(0, len(Watchlist.STATUS_CHOICES) + 1), default=0)

    print(f"\n{BOLD}Filtrer par type :{RESET}")
    print_menu_option(1, "Film")
    print_menu_option(2, "Série")
    print_menu_option(3, "Anime")
    type_choice = input_choice("Type (Entrée = Tous) : ", range(0, 4), default=0)

    query = Watchlist.select().join(Media).where(
        (Watchlist.user == user)
        & (Watchlist.is_deleted == False)
        & (Media.is_deleted == False)
    )

    # Recap des filtres
    recap_parts = []
    if status_choice > 0:
        status_key = Watchlist.STATUS_CHOICES[status_choice - 1][0]
        status_lbl = dict(Watchlist.STATUS_CHOICES)[status_key]
        query = query.where(Watchlist.status == status_key)
        recap_parts.append(f"Statut: {status_lbl}")
    if type_choice > 0:
        media_type = ["movie", "series", "anime"][type_choice - 1]
        query = query.where(Media.media_type == media_type)
        recap_parts.append(f"Type: {type_label(media_type)}")
    recap = " | ".join(recap_parts) if recap_parts else "Aucun filtre"

    entries = list(query.order_by(Media.title))

    print_header("MA LISTE > RÉSULTATS", recap)
    if not entries:
        print_info("\n  Aucune entrée trouvée.")
    else:
        print(f"\n  {GREEN}{len(entries)} entrée(s) :{RESET}\n")
        for i, e in enumerate(entries, 1):
            print(format_watchlist_entry(e, i))
    pause()


def ajouter_a_liste(user):
    """Ajoute un média du catalogue à la liste de l'utilisateur."""
    while True:
        print_header("MA LISTE > AJOUTER")
        print()
        title_search = input(f"{YELLOW}Rechercher un média (titre) : {RESET}").strip()
        if not title_search:
            return
        results = Media.search(title=title_search)
        media = select_media_from_list(results)
        if media is _EMPTY:
            pause()
            continue
        if media is None:
            continue

        existing = Watchlist.get_or_none(
            (Watchlist.user == user) & (Watchlist.media == media)
        )
        if existing and not existing.is_deleted:
            print_error("Ce média est déjà dans votre liste.")
            pause()
            continue

        try:
            if existing and existing.is_deleted:
                existing.is_deleted = False
                existing.status = "plan_to_watch"
                existing.rating = None
                existing.progress = 0
                existing.global_rank = None
                existing.type_rank = None
                existing.started_at = None
                existing.completed_at = None
                existing.save()
            else:
                Watchlist.create(user=user, media=media, status="plan_to_watch")
            ActivityLog.log(user, "add_to_list", media=media, details="Ajouté à la liste")
            print_success(f"'{media}' ajouté à votre liste avec le statut 'A voir'.")
        except Exception as e:
            print_error(f"Erreur : {e}")
        pause()
        return


def changer_statut(user):
    """Change le statut d'un média dans la liste."""
    while True:
        print_header("MA LISTE > CHANGER LE STATUT")
        print()
        entries = Watchlist.select().join(Media).where(
            (Watchlist.user == user) & (Watchlist.is_deleted == False)
        ).order_by(Media.title)
        entry = select_watchlist_entry(entries)
        if entry is _EMPTY:
            pause()
            return
        if entry is None:
            continue

        print_header("MA LISTE > CHANGER LE STATUT", f"Média : {entry.media.title}")
        print()
        print(f"{BOLD}Nouveau statut :{RESET}")
        for i, (key, label) in enumerate(Watchlist.STATUS_CHOICES, 1):
            print_menu_option(i, label)
        status_choice = input_choice("Statut : ", range(1, len(Watchlist.STATUS_CHOICES) + 1))
        new_status = Watchlist.STATUS_CHOICES[status_choice - 1][0]

        old_label = dict(Watchlist.STATUS_CHOICES).get(entry.status, entry.status)
        try:
            entry.update_status(new_status)
            new_label = dict(Watchlist.STATUS_CHOICES)[new_status]
            ActivityLog.log(user, "status_change", media=entry.media, details=f"{old_label} → {new_label}")
            print_success(f"Statut mis à jour : {new_label}")
        except ValueError as e:
            print_error(f"Erreur : {e}")
        pause()
        return


def noter_media(user):
    """Note un média de la liste."""
    while True:
        print_header("MA LISTE > NOTER")
        print()
        entries = Watchlist.select().join(Media).where(
            (Watchlist.user == user) & (Watchlist.is_deleted == False)
        ).order_by(Media.title)
        entry = select_watchlist_entry(entries)
        if entry is _EMPTY:
            pause()
            return
        if entry is None:
            continue

        print_header("MA LISTE > NOTER", f"Média : {entry.media.title}")
        print()
        while True:
            note_str = input(f"{YELLOW}Note (1-10) : {RESET}").strip()
            if note_str.isdigit() and 1 <= int(note_str) <= 10:
                entry.rating = int(note_str)
                try:
                    entry.save()
                    ActivityLog.log(user, "rating", media=entry.media, details=f"★ {entry.rating}/10")
                    print_success(f"Note enregistrée : ★ {entry.rating}/10")
                except ValueError as e:
                    print_error(f"Erreur : {e}")
                pause()
                return
            print_error("Veuillez entrer un nombre entre 1 et 10.")


def maj_progression(user):
    """Met à jour la progression (épisodes vus)."""
    while True:
        print_header("MA LISTE > PROGRESSION")
        print()
        entries = (
            Watchlist.select()
            .join(Media)
            .where((Watchlist.user == user) & (Media.episodes > 1))
            .order_by(Media.title)
        )
        entry = select_watchlist_entry(entries)
        if entry is _EMPTY:
            pause()
            return
        if entry is None:
            continue

        max_ep = entry.media.episodes
        print_header("MA LISTE > PROGRESSION", f"Média : {entry.media.title} ({entry.progress}/{max_ep})")
        print()
        while True:
            prog_str = input(f"{YELLOW}Nouveau nombre d'épisodes vus (0-{max_ep}) : {RESET}").strip()
            if prog_str.isdigit() and 0 <= int(prog_str) <= max_ep:
                entry.progress = int(prog_str)
                entry.save()
                ActivityLog.log(user, "progress", media=entry.media, details=f"{entry.progress}/{max_ep} ep.")
                print_success(f"Progression mise à jour : {entry.progress}/{max_ep}")
                if entry.progress == max_ep and entry.status != "completed":
                    if confirm("Tous les épisodes vus ! Marquer comme terminé ?"):
                        old_label = dict(Watchlist.STATUS_CHOICES).get(entry.status, entry.status)
                        entry.update_status("completed")
                        ActivityLog.log(user, "status_change", media=entry.media, details=f"{old_label} → Terminé")
                        print_success("Statut mis à jour : Terminé")
                pause()
                return
            print_error(f"Veuillez entrer un nombre entre 0 et {max_ep}.")


def retirer_de_liste(user):
    """Retire un média de la liste."""
    while True:
        print_header("MA LISTE > RETIRER")
        print()
        entries = Watchlist.select().join(Media).where(
            (Watchlist.user == user) & (Watchlist.is_deleted == False)
        ).order_by(Media.title)
        entry = select_watchlist_entry(entries)
        if entry is _EMPTY:
            pause()
            return
        if entry is None:
            continue
        if confirm(f"Retirer '{entry.media.title}' de votre liste ?"):
            media_ref = entry.media
            entry.delete_instance()
            ActivityLog.log(user, "remove_from_list", media=media_ref, details="Retiré de la liste")
            print_success("Média retiré de votre liste.")
        else:
            print_info("\n  Annulé.")
        pause()
        return


# ---------------------------------------------------------------------------
# 3. Mes Tops
# ---------------------------------------------------------------------------

def menu_tops(user):
    """Sous-menu Mes Tops."""
    while True:
        print_header("MES TOPS")
        print()
        print_menu_option(1, "Voir mon top global (15 max)")
        print_menu_option(2, "Voir mon top par type (10 max)")
        print_menu_option(3, "Gérer mon top global")
        print_menu_option(4, "Gérer mon top par type")
        print_menu_option(5, "Retour")
        choice = input_choice("Votre choix : ", range(1, 6))

        if choice == 1:
            voir_top_global(user)
        elif choice == 2:
            voir_top_type(user)
        elif choice == 3:
            gerer_top_global(user)
        elif choice == 4:
            gerer_top_type(user)
        elif choice == 5:
            return


def voir_top_global(user):
    """Affiche le top global de l'utilisateur."""
    print_header("MES TOPS > TOP GLOBAL")
    entries = list(user.get_top_global())
    if not entries:
        print_info("\n  Votre top global est vide.")
    else:
        print()
        for e in entries:
            rating_str = f"{YELLOW}★ {e.rating}/10{RESET}" if e.rating else ""
            print(f"  {MAGENTA}{BOLD}#{e.global_rank}{RESET} - {BOLD}{e.media.title}{RESET} {rating_str}")
    pause()


def voir_top_type(user):
    """Affiche le top par type."""
    print_header("MES TOPS > TOP PAR TYPE")
    print()
    print(f"{BOLD}Quel type ?{RESET}")
    media_type = select_media_type()
    tlabel = type_label(media_type)

    print_header(f"MES TOPS > TOP {tlabel.upper()}")
    entries = list(user.get_top_by_type(media_type))
    if not entries:
        print_info(f"\n  Votre top {tlabel} est vide.")
    else:
        print()
        for e in entries:
            rating_str = f"{YELLOW}★ {e.rating}/10{RESET}" if e.rating else ""
            print(f"  {MAGENTA}{BOLD}#{e.type_rank}{RESET} - {BOLD}{e.media.title}{RESET} {rating_str}")
    pause()


def _print_top_summary(entries, rank_attr):
    """Affiche un résumé compact du top actuel."""
    if entries:
        print()
        for e in entries:
            rank = getattr(e, rank_attr)
            print(f"  {DIM}#{rank} - {e.media.title}{RESET}")
        print(f"{DIM}{'-' * 50}{RESET}")


def gerer_top_global(user):
    """Ajouter, retirer ou réordonner dans le top global."""
    while True:
        print_header("MES TOPS > GÉRER TOP GLOBAL")
        current = list(user.get_top_global())
        _print_top_summary(current, "global_rank")
        print()
        print_menu_option(1, "Ajouter un média au top")
        print_menu_option(2, "Retirer un média du top")
        print_menu_option(3, "Réordonner un média")
        print_menu_option(4, "Retour")
        choice = input_choice("Votre choix : ", range(1, 5))

        if choice == 1:
            entries = (
                Watchlist.select()
                .join(Media)
                .where((Watchlist.user == user) & (Watchlist.global_rank.is_null()))
                .order_by(Media.title)
            )
            entry = select_watchlist_entry(entries, "Média à ajouter au top")
            if entry is _EMPTY or entry is None:
                continue
            if len(current) >= 15:
                print_error("Votre top global est plein (15 max).")
                pause()
                continue
            while True:
                pos_str = input(f"{YELLOW}Position (1-15) : {RESET}").strip()
                if pos_str.isdigit() and 1 <= int(pos_str) <= 15:
                    break
                print_error("Position invalide.")
            try:
                entry.set_global_rank(int(pos_str))
                print_success(f"'{entry.media.title}' ajouté en position #{pos_str}.")
            except ValueError as e:
                print_error(f"Erreur : {e}")
            pause()

        elif choice == 2:
            entries = user.get_top_global()
            entry = select_watchlist_entry(entries, "Média à retirer du top")
            if entry is _EMPTY or entry is None:
                continue
            entry.remove_global_rank()
            print_success(f"'{entry.media.title}' retiré du top global.")
            pause()

        elif choice == 3:
            entries = user.get_top_global()
            entry = select_watchlist_entry(entries, "Média à réordonner")
            if entry is _EMPTY or entry is None:
                continue
            while True:
                pos_str = input(f"{YELLOW}Nouvelle position (1-15) : {RESET}").strip()
                if pos_str.isdigit() and 1 <= int(pos_str) <= 15:
                    break
                print_error("Position invalide.")
            try:
                entry.set_global_rank(int(pos_str))
                print_success(f"'{entry.media.title}' déplacé en position #{pos_str}.")
            except ValueError as e:
                print_error(f"Erreur : {e}")
            pause()

        elif choice == 4:
            return


def gerer_top_type(user):
    """Gérer le top par type."""
    print_header("MES TOPS > GÉRER TOP PAR TYPE")
    print()
    print(f"{BOLD}Quel type ?{RESET}")
    media_type = select_media_type()
    tlabel = type_label(media_type)

    while True:
        print_header(f"MES TOPS > GÉRER TOP {tlabel.upper()}")
        current = list(user.get_top_by_type(media_type))
        _print_top_summary(current, "type_rank")
        print()
        print_menu_option(1, "Ajouter un média au top")
        print_menu_option(2, "Retirer un média du top")
        print_menu_option(3, "Réordonner un média")
        print_menu_option(4, "Retour")
        choice = input_choice("Votre choix : ", range(1, 5))

        if choice == 1:
            entries = (
                Watchlist.select()
                .join(Media)
                .where(
                    (Watchlist.user == user)
                    & (Watchlist.type_rank.is_null())
                    & (Media.media_type == media_type)
                )
                .order_by(Media.title)
            )
            entry = select_watchlist_entry(entries, "Média à ajouter au top")
            if entry is _EMPTY or entry is None:
                continue
            if len(current) >= 10:
                print_error(f"Votre top {tlabel} est plein (10 max).")
                pause()
                continue
            while True:
                pos_str = input(f"{YELLOW}Position (1-10) : {RESET}").strip()
                if pos_str.isdigit() and 1 <= int(pos_str) <= 10:
                    break
                print_error("Position invalide.")
            try:
                entry.set_type_rank(int(pos_str))
                print_success(f"'{entry.media.title}' ajouté en position #{pos_str}.")
            except ValueError as e:
                print_error(f"Erreur : {e}")
            pause()

        elif choice == 2:
            entries = user.get_top_by_type(media_type)
            entry = select_watchlist_entry(entries, "Média à retirer du top")
            if entry is _EMPTY or entry is None:
                continue
            entry.remove_type_rank()
            print_success(f"'{entry.media.title}' retiré du top {tlabel}.")
            pause()

        elif choice == 3:
            entries = user.get_top_by_type(media_type)
            entry = select_watchlist_entry(entries, "Média à réordonner")
            if entry is _EMPTY or entry is None:
                continue
            while True:
                pos_str = input(f"{YELLOW}Nouvelle position (1-10) : {RESET}").strip()
                if pos_str.isdigit() and 1 <= int(pos_str) <= 10:
                    break
                print_error("Position invalide.")
            try:
                entry.set_type_rank(int(pos_str))
                print_success(f"'{entry.media.title}' déplacé en position #{pos_str}.")
            except ValueError as e:
                print_error(f"Erreur : {e}")
            pause()

        elif choice == 4:
            return


# ---------------------------------------------------------------------------
# 4. Amis
# ---------------------------------------------------------------------------

def menu_amis(user):
    """Sous-menu Amis."""
    while True:
        print_header("AMIS")
        print()
        print_menu_option(1, "Mon code ami")
        print_menu_option(2, "Ajouter un ami (via code)")
        print_menu_option(3, "Liste de mes amis")
        print_menu_option(4, "Voir le profil d'un ami")
        print_menu_option(5, "Recommander un média à un ami")
        print_menu_option(6, "Mes recommandations reçues")
        print_menu_option(7, "Supprimer un ami")
        print_menu_option(8, "Retour")
        choice = input_choice("Votre choix : ", range(1, 9))

        if choice == 1:
            print_header("AMIS > MON CODE")
            print(f"\n  Votre code ami : {GREEN}{BOLD}{user.friend_code}{RESET}")
            pause()
        elif choice == 2:
            ajouter_ami(user)
        elif choice == 3:
            voir_amis(user)
        elif choice == 4:
            voir_profil_ami(user)
        elif choice == 5:
            recommander_media(user)
        elif choice == 6:
            voir_recommandations(user)
        elif choice == 7:
            supprimer_ami(user)
        elif choice == 8:
            return


def ajouter_ami(user):
    """Ajoute un ami via son code."""
    print_header("AMIS > AJOUTER")
    print()
    code = input(f"{YELLOW}Code ami : {RESET}").strip().upper()
    try:
        friend = user.add_friend(code)
        print_success(f"{friend.username} ajouté(e) à vos amis !")
    except ValueError as e:
        print_error(f"Erreur : {e}")
    pause()


def voir_amis(user):
    """Affiche la liste des amis."""
    print_header("AMIS > LISTE")
    friends = list(user.get_friends())
    if not friends:
        print_info("\n  Vous n'avez pas encore d'amis.")
    else:
        print(f"\n  {GREEN}Vos amis ({len(friends)}) :{RESET}\n")
        for i, f in enumerate(friends, 1):
            print(f"  {CYAN}{i}.{RESET} {BOLD}{f.username}{RESET} {DIM}({f.friend_code}){RESET}")
    pause()


def select_friend(user, prompt="Choisissez un ami"):
    """Sélectionne un ami dans la liste. Retourne _EMPTY si vide, None si annulé."""
    friends = list(user.get_friends())
    if not friends:
        print_info("  Vous n'avez pas encore d'amis.")
        return _EMPTY
    for i, f in enumerate(friends, 1):
        print(f"  {CYAN}{i}.{RESET} {BOLD}{f.username}{RESET} {DIM}({f.friend_code}){RESET}")
    print(f"  {DIM}0. Annuler{RESET}")
    choice = input_choice(f"{prompt} : ", range(0, len(friends) + 1))
    if choice == 0:
        return None
    return friends[choice - 1]


def voir_profil_ami(user):
    """Affiche le profil d'un ami."""
    while True:
        print_header("AMIS > PROFIL")
        print()
        friend = select_friend(user)
        if friend is _EMPTY:
            pause()
            return
        if friend is None:
            continue
        break

    print_header(f"AMIS > PROFIL DE {friend.username.upper()}")

    # Top global
    top_global = list(friend.get_top_global())
    if top_global:
        print(f"\n  {BOLD}Top Global :{RESET}")
        for e in top_global:
            rating_str = f"{YELLOW}★ {e.rating}/10{RESET}" if e.rating else ""
            print(f"    {MAGENTA}#{e.global_rank}{RESET} - {e.media.title} {rating_str}")

    # Derniers terminés
    recent = list(friend.get_recent_completed())
    if recent:
        print(f"\n  {BOLD}Derniers terminés :{RESET}")
        for e in recent:
            rating_str = f"{YELLOW}★ {e.rating}/10{RESET}" if e.rating else ""
            print(f"    - {e.media.title} {rating_str}")

    # Recommandations envoyées à cet ami
    recos = (
        Recommendation.select()
        .where(
            (Recommendation.from_user == user) & (Recommendation.to_user == friend)
        )
        .order_by(Recommendation.created_at.desc())
    )
    reco_list = list(recos)
    if reco_list:
        print(f"\n  {BOLD}Vos recommandations envoyées :{RESET}")
        for r in reco_list:
            msg = f" - {DIM}\"{r.message}\"{RESET}" if r.message else ""
            print(f"    - {r.media.title}{msg}")

    if not top_global and not recent and not reco_list:
        print_info("\n  Aucune donnée à afficher.")
    pause()


def recommander_media(user):
    """Recommande un média à un ami."""
    # Étape 1 : sélection de l'ami
    while True:
        print_header("AMIS > RECOMMANDER")
        print()
        friend = select_friend(user)
        if friend is _EMPTY:
            pause()
            return
        if friend is None:
            continue
        break

    # Étape 2 : recherche et sélection du média
    while True:
        print_header("AMIS > RECOMMANDER", f"A : {friend.username}")
        print()
        title_search = input(f"{YELLOW}Rechercher le média à recommander (titre) : {RESET}").strip()
        if not title_search:
            return
        results = Media.search(title=title_search)
        media = select_media_from_list(results)
        if media is _EMPTY:
            pause()
            continue
        if media is None:
            continue

        message = input_optional("Message (optionnel) : ")

        try:
            user.recommend_to(friend, media, message)
            ActivityLog.log(user, "recommendation", media=media, details=f"Recommandé à {friend.username}")
            print_success(f"'{media.title}' recommandé à {friend.username} !")
        except ValueError as e:
            print_error(f"Erreur : {e}")
        pause()
        return


def voir_recommandations(user):
    """Affiche les recommandations reçues."""
    print_header("AMIS > RECOMMANDATIONS REÇUES")
    recos = list(user.get_received_recommendations())
    if not recos:
        print_info("\n  Aucune recommandation reçue.")
    else:
        print()
        for i, r in enumerate(recos, 1):
            msg = f" - {DIM}\"{r.message}\"{RESET}" if r.message else ""
            date_str = r.created_at.strftime("%d/%m/%Y") if r.created_at else ""
            print(f"  {CYAN}{i}.{RESET} {BOLD}{r.media.title}{RESET} {DIM}(de {r.from_user.username}, {date_str}){RESET}{msg}")
    pause()


def supprimer_ami(user):
    """Supprime un ami."""
    while True:
        print_header("AMIS > SUPPRIMER")
        print()
        friend = select_friend(user)
        if friend is _EMPTY:
            pause()
            return
        if friend is None:
            continue
        if confirm(f"Supprimer {friend.username} de vos amis ?"):
            user.remove_friend(friend)
            print_success(f"{friend.username} supprimé(e) de vos amis.")
        else:
            print_info("\n  Annulé.")
        pause()
        return


# ---------------------------------------------------------------------------
# 5. Statistiques
# ---------------------------------------------------------------------------

def menu_stats(user):
    """Sous-menu Statistiques."""
    while True:
        print_header("STATISTIQUES")
        print()
        print_menu_option(1, "Nombre total par type")
        print_menu_option(2, "Nombre total d'épisodes regardés")
        print_menu_option(3, "Note moyenne globale et par type")
        print_menu_option(4, "Note moyenne par genre")
        print_menu_option(5, "Distribution par statut")
        print_menu_option(6, "Retour")
        choice = input_choice("Votre choix : ", range(1, 7))

        if choice == 6:
            return

        stats = user.get_stats()

        if choice == 1:
            print_header("STATISTIQUES > PAR TYPE")
            print()
            print(f"  Films   : {BOLD}{stats['total_movies']}{RESET}")
            print(f"  Séries  : {BOLD}{stats['total_series']}{RESET}")
            print(f"  Animes  : {BOLD}{stats['total_animes']}{RESET}")
            total = stats["total_movies"] + stats["total_series"] + stats["total_animes"]
            print(f"  {DIM}{'─' * 20}{RESET}")
            print(f"  Total   : {GREEN}{BOLD}{total}{RESET}")
            pause()

        elif choice == 2:
            print_header("STATISTIQUES > ÉPISODES")
            print(f"\n  Épisodes regardés : {GREEN}{BOLD}{stats['total_episodes']}{RESET}")
            pause()

        elif choice == 3:
            print_header("STATISTIQUES > NOTES MOYENNES")
            avg = stats["avg_rating"]
            print()
            print(f"  Moyenne globale : {YELLOW}{BOLD}{avg if avg else 'N/A'}{RESET}")
            print(f"  {DIM}{'─' * 20}{RESET}")
            print(f"  Moyenne Films   : {BOLD}{stats['avg_rating_movie'] or 'N/A'}{RESET}")
            print(f"  Moyenne Séries  : {BOLD}{stats['avg_rating_series'] or 'N/A'}{RESET}")
            print(f"  Moyenne Animes  : {BOLD}{stats['avg_rating_anime'] or 'N/A'}{RESET}")
            pause()

        elif choice == 4:
            print_header("STATISTIQUES > MOYENNES PAR GENRE")
            avg_genre = stats["avg_by_genre"]
            if not avg_genre:
                print_info("\n  Aucune donnée.")
            else:
                print()
                for gname, avg in sorted(avg_genre.items()):
                    print(f"  {gname:20s} : {YELLOW}{BOLD}{avg}/10{RESET}")
            pause()

        elif choice == 5:
            print_header("STATISTIQUES > DISTRIBUTION PAR STATUT")
            dist = stats["status_distribution"]
            if not dist:
                print_info("\n  Aucune donnée.")
            else:
                print()
                for label, count in sorted(dist.items()):
                    bar = f"{CYAN}{'█' * count}{RESET}"
                    print(f"  {label:15s} : {bar} {BOLD}{count}{RESET}")
            pause()


# ---------------------------------------------------------------------------
# 6. Fil d'actualité
# ---------------------------------------------------------------------------

def menu_fil_actualite(user):
    """Affiche le fil d'actualité (activité des amis + propre historique)."""
    while True:
        print_header("FIL D'ACTUALITÉ")
        print()
        print_menu_option(1, "Activité de mes amis")
        print_menu_option(2, "Mon historique")
        print_menu_option(3, "Retour")
        choice = input_choice("Votre choix : ", range(1, 4))

        if choice == 1:
            print_header("FIL D'ACTUALITÉ > MES AMIS")
            activities = list(user.get_friends_activity(limit=20))
            if not activities:
                print_info("\n  Aucune activité récente de vos amis.")
            else:
                print()
                for entry in activities:
                    print(format_activity_event(entry))
            pause()

        elif choice == 2:
            print_header("FIL D'ACTUALITÉ > MON HISTORIQUE")
            activities = list(user.get_activity(limit=20))
            if not activities:
                print_info("\n  Aucune activité enregistrée.")
            else:
                print()
                for entry in activities:
                    print(format_activity_event(entry))
            pause()

        elif choice == 3:
            return


# ---------------------------------------------------------------------------
# 7. Mon profil
# ---------------------------------------------------------------------------

def menu_profil(user):
    """Sous-menu Mon Profil."""
    while True:
        print_header("MON PROFIL")
        print()
        print_menu_option(1, "Voir mon profil")
        print_menu_option(2, "Changer mon mot de passe")
        print_menu_option(3, "Modifier mon email")
        print_menu_option(4, "Supprimer mon compte")
        print_menu_option(5, "Retour")
        choice = input_choice("Votre choix : ", range(1, 6))

        if choice == 1:
            voir_profil(user)
        elif choice == 2:
            changer_mot_de_passe(user)
        elif choice == 3:
            modifier_email(user)
        elif choice == 4:
            result = supprimer_compte(user)
            if result == "ACCOUNT_DELETED":
                return "ACCOUNT_DELETED"
        elif choice == 5:
            return


def voir_profil(user):
    """Affiche le profil de l'utilisateur."""
    print_header("MON PROFIL > INFORMATIONS")
    print()

    nb_amis = len(list(user.get_friends()))
    nb_medias = Watchlist.select().where(Watchlist.user == user).count()
    created_str = user.created_at.strftime("%d/%m/%Y") if user.created_at else "N/A"

    print(f"  Nom d'utilisateur : {BOLD}{user.username}{RESET}")
    print(f"  Email             : {BOLD}{user.email}{RESET}")
    print(f"  Code ami          : {GREEN}{BOLD}{user.friend_code}{RESET}")
    print(f"  Inscrit le        : {DIM}{created_str}{RESET}")
    print(f"  {DIM}{'─' * 30}{RESET}")
    print(f"  Amis              : {BOLD}{nb_amis}{RESET}")
    print(f"  Médias en liste   : {BOLD}{nb_medias}{RESET}")
    pause()


def changer_mot_de_passe(user):
    """Change le mot de passe de l'utilisateur."""
    print_header("MON PROFIL > CHANGER MOT DE PASSE")
    print()

    current = getpass.getpass(f"{YELLOW}Mot de passe actuel : {RESET}").strip()
    if not User.check_password(current, user.password):
        print_error("Mot de passe actuel incorrect.")
        pause()
        return

    while True:
        new_pass = getpass.getpass(f"{YELLOW}Nouveau mot de passe : {RESET}").strip()
        if len(new_pass) < 8:
            print_error("Le mot de passe doit contenir au moins 8 caractères.")
            continue
        confirm_pass = getpass.getpass(f"{YELLOW}Confirmer le nouveau mot de passe : {RESET}").strip()
        if new_pass != confirm_pass:
            print_error("Les mots de passe ne correspondent pas.")
            continue
        break

    user.password = User.hash_password(new_pass)
    user.token_version += 1
    user.save()
    print_success("Mot de passe modifié avec succès.")
    pause()


def modifier_email(user):
    """Modifie l'email de l'utilisateur."""
    print_header("MON PROFIL > MODIFIER EMAIL")
    print()
    print(f"  Email actuel : {BOLD}{user.email}{RESET}\n")

    while True:
        new_email = input(f"{YELLOW}Nouvel email : {RESET}").strip()
        if not new_email or "@" not in new_email:
            print_error("Email invalide.")
            continue
        if User.get_or_none(User.email == new_email):
            print_error("Cet email est déjà utilisé.")
            continue
        break

    user.email = new_email
    user.save()
    print_success(f"Email modifié : {new_email}")
    pause()


def supprimer_compte(user):
    """Supprime le compte de l'utilisateur après double confirmation."""
    print_header("MON PROFIL > SUPPRIMER MON COMPTE")
    print()
    print(f"  {RED}{BOLD}ATTENTION : Cette action est irréversible !{RESET}")
    print("  Toutes vos données seront supprimées (liste, tops, amis, recommandations).\n")

    if not confirm("Êtes-vous sûr de vouloir supprimer votre compte ?"):
        print_info("\n  Annulé.")
        pause()
        return None

    if not confirm("Dernière confirmation : supprimer définitivement le compte ?"):
        print_info("\n  Annulé.")
        pause()
        return None

    username = user.username
    user.soft_delete_cascade()
    print_success(f"Le compte '{username}' a été supprimé.")
    pause()
    return "ACCOUNT_DELETED"


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------

def ensure_database_exists():
    """Vérifie que la base de données existe, la crée si nécessaire."""
    db_name = os.getenv("DB_NAME", "media_tracker")
    conn = pymysql.connect(
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", 3306)),
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
    finally:
        conn.close()


def main():
    """Point d'entrée principal de l'application CLI."""
    try:
        ensure_database_exists()
        db.connect()
        create_tables()
    except Exception as e:
        print(f"{RED}Erreur de connexion à la base de données : {e}{RESET}")
        print(f"{YELLOW}Vérifiez votre fichier .env et que MySQL est démarré.{RESET}")
        return

    try:
        while True:
            user = menu_auth()
            if user is None:
                break
            menu_principal(user)
    finally:
        if not db.is_closed():
            db.close()


if __name__ == "__main__":
    main()
