"""
store/management/commands/show_slugs.py

Run:  python manage.py show_slugs

Prints every category slug exactly as stored in the database.
Copy-paste these into your base.html dropdown links.
"""

from django.core.management.base import BaseCommand
from store.models import Category


class Command(BaseCommand):
    help = 'Print all category and subcategory slugs from the database'

    def handle(self, *args, **options):
        parents = Category.objects.filter(
            parent=None, is_active=True
        ).prefetch_related('children').order_by('order', 'name')

        self.stdout.write('\n' + '='*65)
        self.stdout.write('  CATEGORY SLUGS  —  use these exactly in your base.html')
        self.stdout.write('='*65)

        for parent in parents:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\n[PARENT]  name="{parent.name}"  '
                    f'→  ?category={parent.slug}'
                )
            )
            children = parent.children.filter(is_active=True).order_by('order', 'name')
            if children:
                for child in children:
                    self.stdout.write(
                        f'  [SUB]  name="{child.name}"  '
                        f'→  ?sub={child.slug}'
                    )
            else:
                self.stdout.write('  (no subcategories)')

        self.stdout.write('\n' + '='*65)
        self.stdout.write(
            '\nCopy the ?sub=<slug> values into your base.html dropdown links.\n'
        )
