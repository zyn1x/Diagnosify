from .api import router
from .assessment import AssessmentView, Catalogue, VitalView
from .library import DiseaseView, MedicineView, PharmacyView
from .replay import PredictionView
from .reports import ReportView

router.register("assessments", AssessmentView, basename="assessment")
router.register("vitals", VitalView, basename="vital")
router.register("symptoms", Catalogue, basename="symptom")

router.register("reports", ReportView, basename="report")

router.register("diseases", DiseaseView, basename="disease")

router.register("medicines", MedicineView, basename="medicine")
router.register("pharmacies", PharmacyView, basename="pharmacy")

router.register("predictions", PredictionView, basename="prediction")
