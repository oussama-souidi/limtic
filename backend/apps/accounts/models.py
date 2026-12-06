from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("L'adresse e-mail est obligatoire.")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True, role=User.Role.SUPER_ADMIN)
        return self.create_user(email, password, **extra)


class User(AbstractUser):
    """Login account. A researcher account is linked to its `lab.Membre` record (0..1)."""

    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super-administrateur"
        ADMIN = "ADMIN", "Administrateur"
        CHERCHEUR = "CHERCHEUR", "Chercheur"
        MEMBRE = "MEMBRE", "Membre (visiteur authentifié)"

    username = None
    email = models.EmailField("e-mail", unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBRE)
    membre = models.OneToOneField(
        "lab.Membre", null=True, blank=True, on_delete=models.SET_NULL, related_name="compte"
    )

    # Optional two-step login (TOTP). The secret is encrypted like the CIN; the last accepted
    # time step blocks replaying a code within its 30-second window.
    totp_secret_chiffre = models.TextField(blank=True, editable=False)
    totp_active = models.BooleanField(default=False)
    totp_dernier_pas = models.BigIntegerField(null=True, blank=True, editable=False)
    # One-time recovery codes for a lost phone, stored as SHA-256 hashes; each works once.
    totp_codes_secours = models.JSONField(default=list, blank=True, editable=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    @property
    def is_admin(self):
        return self.role in (self.Role.ADMIN, self.Role.SUPER_ADMIN)

    @property
    def is_super_admin(self):
        return self.role == self.Role.SUPER_ADMIN

    def __str__(self):
        return self.email

    @property
    def totp_secret(self) -> str:
        from apps.lab.models import _fernet

        return _fernet().decrypt(self.totp_secret_chiffre.encode()).decode() \
            if self.totp_secret_chiffre else ""

    def set_totp_secret(self, secret: str):
        from apps.lab.models import _fernet

        self.totp_secret_chiffre = _fernet().encrypt(secret.encode()).decode() if secret else ""

    def use_recovery_code(self, code: str) -> bool:
        """True once per recovery code; the used code is removed."""
        from .totp import hash_recovery_code

        h = hash_recovery_code(code)
        if h not in (self.totp_codes_secours or []):
            return False
        self.totp_codes_secours = [c for c in self.totp_codes_secours if c != h]
        self.save(update_fields=["totp_codes_secours"])
        return True

    def check_totp(self, code: str) -> bool:
        """True once per valid code; records the step so the same code cannot be reused."""
        from .totp import matching_step

        step = matching_step(self.totp_secret, code) if self.totp_secret else None
        if step is None or (self.totp_dernier_pas is not None and step <= self.totp_dernier_pas):
            return False
        self.totp_dernier_pas = step
        self.save(update_fields=["totp_dernier_pas"])
        return True
