import re

# Regex compilée une seule fois au chargement du module pour éviter
# de recompiler à chaque appel — gain négligeable mais bonne pratique.
# Pattern : local-part @ domaine . TLD (min 2 caractères)
# Limitation connue : ne valide pas les TLDs exotiques très récents,
# mais couvre 99 % des cas réels sans complexité excessive.
_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def is_valid_email(email):
    """Valide le format d'une adresse email par regex.

    Vérifie la structure syntaxique uniquement — ne garantit pas que
    l'adresse existe réellement (pas de vérification MX ni envoi de mail).

    Returns:
        bool: True si le format est valide.
    """
    return bool(_EMAIL_RE.match(email))


def is_valid_password(password):
    """Valide qu'un mot de passe respecte la longueur minimale (8 caractères).

    La politique de mot de passe est volontairement simple pour ce projet
    scolaire. En production, on ajouterait des règles de complexité
    (majuscule, chiffre, caractère spécial) et un check contre des listes
    de mots de passe courants.

    Returns:
        bool: True si le mot de passe fait au moins 8 caractères.
    """
    return len(password) >= 8
