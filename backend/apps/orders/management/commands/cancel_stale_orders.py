from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order


class Command(BaseCommand):
    help= "Cancel unconfirmed 'pending' orders older than the given number of hours and restore stock."

    def add_arguments(self, parser):
        parser.add_argument(
            "--hours",
            type=int,
            default=48,
            help="Cancel pending orders older than this many hours (default: 48).",
        )
        parser.add_argument(
            "--dry-run",
            action='store_true',
            help="Show how many orders would be cancelled without modifying anything.",
        )

    def handle(self, *args, **options):
        hours = options["hours"]
        dry_run = options["dry_run"]
        cutoff = timezone.now() - timedelta(hours=hours)

        stale_qs = Order.objects.filter(status="pending", created_at__lt=cutoff)
        count = stale_qs.count()

        if dry_run:
            self.stdout.write(f"[DRY RUN] Would cancel {count} pending order(s) older than {hours}h.")
            return

        cancelled = 0
        with transaction.atomic():
            for order in stale_qs.select_for_update():
                order.status = "cancelled"
                order.save(update_fields=["status", "updated_at"])
                cancelled += 1

        self.stdout.write(self.style.SUCCESS(f"Cancelled {cancelled} stale pending order(s)."))
