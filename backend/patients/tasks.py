from pathlib import Path

from celery import shared_task
from django.db import transaction

from .documents import pages, parse_lines
from .records import Lab, Report


@shared_task(soft_time_limit=90, time_limit=120, ignore_result=True)
def process(report_id):
    if not Report.objects.filter(pk=report_id, status="queued").update(
        status="processing"
    ):
        return
    try:
        report = Report.objects.get(pk=report_id)
        results = []
        for i, text in enumerate(pages(Path(report.file.path)), 1):
            if len(text) > 100000:
                raise ValueError("Page too large")
            for fields in parse_lines(text):
                results.append(Lab(report=report, page=i, **fields))
                if len(results) > 200:
                    raise ValueError("Too many results")
        with transaction.atomic():
            Report.objects.select_for_update().get(pk=report_id)
            Lab.objects.bulk_create(results)
            Report.objects.filter(pk=report_id).update(
                status="review" if results else "unrecognized"
            )
    except Exception:  # noqa: BLE001 - redact all third-party document errors at the worker boundary
        Report.objects.filter(pk=report_id).update(status="failed")
