from django.core.management.base import BaseCommand
from accounts.models import CustomUser

class Command(BaseCommand):
    help = "Cria o superusuario master do sistema"

    def handle(self, *args, **options):
        email = input("E-mail do admin: ").strip()
        first_name = input("Nome: ").strip()
        last_name = input("Sobrenome: ").strip()
        password = input("Senha: ").strip()
        if CustomUser.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f"Usuario {email} ja existe."))
            return
        user = CustomUser.objects.create_superuser(
            email=email, password=password, first_name=first_name, last_name=last_name,
        )
        self.stdout.write(self.style.SUCCESS(f"Superusuario {user.email} criado com sucesso!"))
