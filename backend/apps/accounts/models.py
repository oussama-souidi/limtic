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
