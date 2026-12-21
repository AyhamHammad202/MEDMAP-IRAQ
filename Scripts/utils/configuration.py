BAGHDAD_CENTER = (33.3152, 44.3661)
PROJECT_NAME = "MEDMAP IRAQ"


# Clinic analysis settings (used by utils/clinic_analysis.py)
CATCHMENT_RADIUS_KM = 2.0          # area whose residents are assumed to use a nearby clinic
SERVICE_RADIUS_KM = 3.0            # area searched for other specialties and same-specialty clinics
VISITS_PER_PERSON_PER_YEAR = 2.5   # planning assumption used to estimate expected demand
POPULATION_POINTS_PATH = "../Data/Processed/Accessibility/population_accessibility.csv"
ROAD_DATABASE_PATH = "../Database/medmap_iraq.sqlite"

# Scenario engine defaults (utils/scenario_engine.py). The values match the project's
# 15-minute visit used in decision_engine.py. Servers per clinic is an assumption (the project's
# single-clinic test uses 2); 3 keeps a normal day below saturation. Change it in the page.
DEFAULT_SERVERS_PER_CLINIC = 3
DEFAULT_SERVICE_MINUTES = 15.0
DEFAULT_OPERATING_HOURS = 8.0
ROAD_MINUTES_PER_KM = 60 / 35      # routing.py estimates 35 km/h when no road route exists
HIGH_ACCESS_MINUTES = 15           # accessibility_analysis.py: up to 15 min is High Accessibility
MODERATE_ACCESS_MINUTES = 30       # up to 30 min is Moderate Accessibility
WAIT_CAP_MINUTES = 120             # a clinic that cannot keep up is scored at this wait (patients seek care elsewhere)
LONG_WAIT_MINUTES = 30             # a clinic with a longer mean wait counts as a long-wait clinic
PATIENT_CHOICE_DECAY_KM = 3.0      # attractiveness of a clinic falls by 1/e every 3 km
PATIENT_CHOICE_MAX_KM = 10.0       # patients do not choose clinics farther than this when others are open
CROWDING_ITERATIONS = 15           # rounds of shifting demand away from overloaded clinics
