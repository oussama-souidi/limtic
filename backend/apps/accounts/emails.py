from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def reset_link(user) -> str:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return f"{settings.SITE_URL}/reinitialiser?uid={uid}&token={token}"


def send_invitation(user):
    send_mail(
        "Votre compte LIMTIC",
        "Bonjour,\n\nUn compte a été créé pour vous sur le site du laboratoire LIMTIC.\n"
        f"Choisissez votre mot de passe (lien valable 3 jours) :\n{reset_link(user)}\n",
        None,
        [user.email],
    )


def send_password_reset(user):
    send_mail(
        "Réinitialisation de votre mot de passe LIMTIC",
        "Bonjour,\n\nPour choisir un nouveau mot de passe, ouvrez ce lien (valable 3 jours) :\n"
        f"{reset_link(user)}\n\nSi vous n'êtes pas à l'origine de cette demande, ignorez ce message.\n",
        None,
        [user.email],
    )
