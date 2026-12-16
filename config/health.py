from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.http import JsonResponse
from django.views.decorators.http import require_GET

@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        engine = connection.vendor
        return JsonResponse({'status': 'ok', 'database': 'ok', 'database_engine': engine, 'persistent_storage': engine == 'postgresql', 'migrations': 'ok' if not pending else 'pending'})
    except Exception:
        return JsonResponse({'status': 'error', 'database': 'unavailable'}, status=503)
