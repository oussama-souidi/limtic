from django.db import models


class ContactMessage(models.Model):
    """Message sent through the public contact form (§3.9)."""

    nom = models.CharField(max_length=150)
    email = models.EmailField()
    sujet = models.CharField(max_length=200)
    message = models.TextField(max_length=5000)
    lu = models.BooleanField(default=False)
    recu_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recu_le"]

    def __str__(self):
        return f"{self.nom} — {self.sujet}"
