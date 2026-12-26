from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.orders.models import Order
from apps.orders.services import cancel_order


class Command(BaseCommand):
    help = "Cancel unconfirmed 'pending' orders older than the given number of hours and restore stock."

    def add_arguments(self, parser):
        parser.add_argument(
            "--hours",
            type=int,
            default=48,
            help="Cancel pending orders older than this many hours (default: 48).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show how many orders would be cancelled without modifying anything.",
        )

    def handle(self, *args, **options):
        hours = options["hours"]
        dry_run = options["dry_run"]
        cutoff = timezone.now() - timedelta(hours=hours)

        stale_ids = list(
            Order.objects.filter(status="pending", created_at__lt=cutoff).values_list("pk", flat=True)
        )

        if dry_run:
            self.stdout.write(f"[DRY RUN] Would cancel {len(stale_ids)} pending order(s) older than {hours}h.")
            return

        cancelled = 0
        for order_id in stale_ids:
            try:
                cancel_order(order_id)
                cancelled += 1
            except (Order.DoesNotExist, ValidationError):
                # Order was deleted or changed to a non-cancellable status right before we locked it
                continue

        self.stdout.write(self.style.SUCCESS(f"Cancelled {cancelled} stale pending order(s)."))