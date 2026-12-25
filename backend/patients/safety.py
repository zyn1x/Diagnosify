from .models import Profile

"""Limited unreviewed research screen. See docs/MEDICAL_SAFETY.md."""


VERSION = "medline-v1"
CRITICAL = {"breathing-difficulty", "loss-of-consciousness", "chest-discomfort"}


def evaluate(age, states, active=True):
    if any(states.get(code) == "present" for code in CRITICAL):
        return "emergency"
    if not active:
        return "safety_unavailable"
    if age is None:
        return "profile_required"
    if age < 18:
        return "unsupported"
    if any(states.get(code) != "absent" for code in CRITICAL):
        return "insufficient_information"
    if not any(v == "present" for v in states.values()):
        return "insufficient_information"
    return "questionnaire"


def screen(obj):
    from .records import SafetyPolicy

    age = Profile.objects.filter(owner=obj.owner).values_list("age", flat=True).first()
    states = dict(obj.findings.values_list("symptom_id", "state"))
    active = SafetyPolicy.objects.filter(version=VERSION, enabled=True).exists()
    obj.status = evaluate(age, states, active)
    obj.safety_version = VERSION
    obj.save()
