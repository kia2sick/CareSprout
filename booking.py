"""Fictional providers, visit preparation templates, and sample opening hours."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PROVIDERS = {
    # Keep the existing ID so saved bookings and doctor configuration still work.
    "patricia": "Dr. Avery Holloway",
    "rivera": "Dr. Sam Rivera",
    "singh": "Dr. Amara Singh",
    "park": "Dr. Noah Park",
    "clinic": "Community clinic team",
    "lab": "Laboratory team",
    "ellis": "Dr. Jordan Ellis",
    "bennett": "Dr. Lena Bennett",
    "morgan": "Dr. Riley Morgan",
    "reyes": "North Grove Lab team",
    "quinn": "Dr. Quinn Marlowe",
    "nolan": "Dr. Rowan Nolan",
}

# These locations are fictional. Providers at the same site can offer different visits.
CLINICS = {
    "maple": {"name": "Maple Grove Clinic", "address": "12 Sprout Lane", "providers": ("patricia", "clinic", "quinn", "lab")},
    "north": {"name": "North Grove Health Centre", "address": "40 Willow Garden Road", "providers": ("rivera", "ellis", "reyes")},
    "west": {"name": "West Garden Clinic", "address": "8 Fern Walk", "providers": ("singh", "bennett")},
    "lake": {"name": "Lakeside Medical Centre", "address": "25 Petal Way", "providers": ("park", "morgan", "nolan")},
}
PROVIDER_CLINICS = {provider: key for key, clinic in CLINICS.items() for provider in clinic["providers"]}

# Each visit type lists the providers who offer it.
SERVICES = {
    "Primary care": {
        "General checkup": ("patricia", "rivera", "ellis", "quinn"),
        "Family doctor consultation": ("patricia", "rivera", "ellis", "quinn"),
        "Follow-up visit": ("patricia", "rivera", "ellis"),
        "Medication review": ("patricia", "rivera", "ellis"),
    },
    "Preventive care and tests": {
        "Vaccination": ("clinic", "patricia", "ellis", "quinn"),
        "Bloodwork": ("lab", "reyes"),
        "Blood pressure check": ("clinic", "rivera", "ellis"),
    },
    "Specialist visits": {
        "Dermatology consultation": ("singh", "park", "bennett"),
        "Skin concern follow-up": ("singh", "park", "bennett"),
        "Allergy consultation": ("park", "morgan", "nolan"),
    },
}

VISIT_GUIDES = {
    "Primary care": (
        "Talk through your concerns and review next steps with your provider.",
        "About 20–30 minutes.",
        "Your question list and a list of current medications.",
    ),
    "Preventive care and tests": (
        "Staff confirm the visit details before the scheduled check, vaccination, or sample collection.",
        "About 10–30 minutes, depending on the visit.",
        "Any requisition, vaccination record, or clinic paperwork relevant to your visit.",
    ),
    "Specialist visits": (
        "Discuss your symptoms and history with the specialist, then review possible next steps.",
        "About 20–40 minutes.",
        "Any referral or relevant records, plus questions you want to ask.",
    ),
}

# Weekday numbers start at Monday (0). Missing days are unavailable.
HOURS = {
    "patricia": {0: ("09:00", "10:30"), 2: ("13:00", "14:30")},
    "rivera": {1: ("09:30", "11:00"), 3: ("13:30", "15:00")},
    "singh": {0: ("13:30", "15:00"), 4: ("09:00", "10:30")},
    "park": {2: ("09:00", "11:00"), 4: ("13:30", "15:30")},
    "clinic": {1: ("10:00", "11:30"), 3: ("09:00", "10:30")},
    "lab": {0: ("08:00", "09:30"), 2: ("08:30", "10:00"), 4: ("08:00", "09:00")},
    "ellis": {1: ("13:00", "14:30"), 4: ("09:30", "11:00")},
    "bennett": {1: ("10:00", "11:30"), 3: ("13:00", "14:30")},
    "morgan": {0: ("09:30", "11:00"), 3: ("14:00", "15:30")},
    "reyes": {1: ("08:00", "09:00"), 3: ("08:30", "10:00")},
    "quinn": {2: ("09:30", "11:00"), 4: ("13:00", "15:00")},
    "nolan": {1: ("14:00", "15:30"), 3: ("10:00", "11:30")},
}


PREPARATION = {
    "General checkup": (
        "Write down what you would like to cover at your checkup.",
        "Gather any recent results or screening records you want to discuss.",
    ),
    "Family doctor consultation": (
        "List your main concerns and when they started.",
        "Bring any relevant records from other clinics or providers.",
    ),
    "Follow-up visit": (
        "Bring any notes or documents from your previous visit.",
        "Note what has changed and which questions are still open.",
    ),
    "Medication review": (
        "List your medications, vitamins, and supplements, including doses if known.",
        "Write down questions about how you take them, side effects, or refills.",
    ),
    "Vaccination": (
        "Locate your vaccination record if you have one.",
        "Ask the clinic which forms to bring and note any prior vaccine reactions to discuss.",
    ),
    "Bloodwork": (
        "Check whether your doctor or lab asked you to fast for your particular test.",
        "If fasting is required, follow the lab's instructions. Plain water is usually allowed, but confirm with your lab.",
        "Ask about medications, vitamins, and supplements. Change medications only as directed by your provider.",
        "Bring your test requisition and any other documents the lab requests.",
        "Tell the person drawing your blood if you have felt faint during a previous blood draw.",
    ),
    "Blood pressure check": (
        "Bring any home readings you already have, with dates if you recorded them.",
        "Ask whether the clinic wants you to bring your home monitor.",
    ),
    "Dermatology consultation": (
        "Note when the skin concern started and how it has changed.",
        "Bring a list of products you have tried and any photos that show the change.",
    ),
    "Skin concern follow-up": (
        "Note changes you have noticed since the last visit.",
        "Write down how you used the previous treatment and any problems you want to discuss.",
    ),
    "Allergy consultation": (
        "Note suspected triggers, symptoms, and when reactions occurred.",
        "Bring prior allergy results if available and ask the clinic about preparation before testing.",
    ),
}


def slot_taken(visits, provider, day, time):
    return any(
        visit.get("provider_id") == provider and visit["date"] == day
        and visit["time"] == time and not visit["cancelled"]
        for visit in visits
    )


def booking_days():
    try:
        today = datetime.now(ZoneInfo("America/Toronto")).date()
    except ZoneInfoNotFoundError:
        today = date.today()
    return [today + timedelta(days=offset) for offset in range(1, 15)]


def available_slots(visits, providers, days=None):
    slots = {}
    for day in booking_days() if days is None else days:
        day_key = day.isoformat()
        for provider in providers:
            for time in HOURS[provider].get(day.weekday(), ()):
                if not slot_taken(visits, provider, day_key, time):
                    key = f"{day_key}/{time}/{provider}"
                    slots[key] = (day.strftime("%a, %b %d"), day_key, time, provider)
    return dict(sorted(slots.items()))
