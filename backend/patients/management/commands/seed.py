from django.core.management.base import BaseCommand
from patients.records import Symptom


class Command(BaseCommand):
    help = "Initialize local demonstration symptom vocabulary. No disease mappings."

    def handle(self, *args, **options):
        for name in (
            "Cough",
            "Headache",
            "Fever",
            "Fatigue",
            "Nausea",
            "Dizziness",
            "Sore throat",
            "Runny nose",
            "Abdominal pain",
            "Back pain",
            "Chills",
            "Vomiting",
            "Rash",
            "Joint pain",
            "Breathing difficulty",
            "Chest discomfort",
            "Loss of consciousness",
        ):
            Symptom.objects.get_or_create(
                code=name.lower().replace(" ", "-"), defaults={"name": name}
            )

        from patients.vocabulary import CATALOGUE

        for code, entry in CATALOGUE.items():
            Symptom.objects.get_or_create(code=code, defaults={"name": entry["name"]})
        from patients.records import SafetyPolicy

        SafetyPolicy.objects.get_or_create(
            version="medline-v1",
            defaults={"source": "https://medlineplus.gov/ency/article/001927.htm"},
        )

        from patients.records import Question

        for index, (field, prompt) in enumerate(
            [
                (
                    "history",
                    "What changes have you noticed relative to your usual symptoms?",
                ),
                ("frequency", "How often do these symptoms occur?"),
                ("location", "Where do you feel these symptoms?"),
                ("onset", "How did the symptoms begin?"),
                ("duration", "What is the duration of each symptom?"),
                ("severity", "How severe is each symptom?"),
            ]
        ):
            Question.objects.get_or_create(
                field=field, defaults={"prompt": prompt, "priority": index}
            )

        from patients.records import Disease

        Disease.objects.get_or_create(
            name="Unstable angina",
            defaults={
                "code": "I20.0",
                "description": "Reduced oxygen delivery to the heart can cause an emergency. Seek immediate emergency care for suspected symptoms.",
                "symptoms": "Chest pressure, sometimes at rest.",
                "causes": "Narrowed coronary arteries.",
                "risks": "Smoking and diabetes.",
                "investigations": "ECG and blood tests.",
                "treatments": "Urgent hospital care can include medicines to prevent clots or improve blood flow.",
                "complications": "Heart attack.",
                "reference": "https://medlineplus.gov/ency/article/000201.htm",
                "verified": "2026-12-25",
            },
        )

        from patients.records import Pharmacy

        for name, url in [
            ("Tata 1mg", "https://www.1mg.com/"),
            ("PharmEasy", "https://pharmeasy.in/"),
            ("Apollo Pharmacy", "https://www.apollopharmacy.in/"),
        ]:
            Pharmacy.objects.get_or_create(
                name=name, defaults={"url": url, "verified": "2026-12-25"}
            )

        from patients.records import MedicalSource
        from patients.retrieval import ingest

        for term, content in [
            (
                "biopsy",
                "A biopsy collects cells or tissue so a pathologist can examine the sample.",
            ),
            (
                "benign",
                "Benign means noncancerous. A benign tumor can grow without spreading elsewhere.",
            ),
        ]:
            source, created = MedicalSource.objects.get_or_create(
                url="https://www.cancer.gov/publications/dictionaries/cancer-terms/def/"
                + term,
                defaults={
                    "title": "National Cancer Institute · " + term,
                    "license": "NCI text reuse, adapted with attribution · https://www.cancer.gov/policies/copyright-reuse",
                    "content": content,
                    "approved": True,
                },
            )
            if source.approved and (created or not source.passages.exists()):
                ingest(source)

        from patients.education import seed_topics

        seed_topics()
