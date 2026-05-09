"""Exercise catalog — deterministic knowledge base.

Every exercise is tagged with muscle groups, movement pattern, required
equipment, and an equivalence group. Exercises within the same equivalence
group can substitute each other when equipment is unavailable.
"""

from app.models.domain import Exercise, MuscleGroup as MG, MovementPattern as MP, Equipment as EQ


_CATALOG: list[Exercise] = [
    # ── Push Horizontal ──────────────────────────────────────────────────
    Exercise(id="bench_bb", name="Développé couché barre", muscle_primary=MG.CHEST,
             muscle_secondary=[MG.TRICEPS, MG.SHOULDERS], pattern=MP.PUSH_HORIZONTAL,
             equipment=[EQ.BARBELL, EQ.BENCH], difficulty=3, equivalence_group="push_h_flat"),
    Exercise(id="bench_db", name="Développé couché haltères", muscle_primary=MG.CHEST,
             muscle_secondary=[MG.TRICEPS, MG.SHOULDERS], pattern=MP.PUSH_HORIZONTAL,
             equipment=[EQ.DUMBBELL, EQ.BENCH], difficulty=3, equivalence_group="push_h_flat"),
    Exercise(id="bench_machine", name="Développé couché machine", muscle_primary=MG.CHEST,
             muscle_secondary=[MG.TRICEPS], pattern=MP.PUSH_HORIZONTAL,
             equipment=[EQ.MACHINE], difficulty=1, equivalence_group="push_h_flat"),
    Exercise(id="pushup_weighted", name="Pompes lestées", muscle_primary=MG.CHEST,
             muscle_secondary=[MG.TRICEPS, MG.SHOULDERS], pattern=MP.PUSH_HORIZONTAL,
             equipment=[EQ.BODYWEIGHT], difficulty=2, equivalence_group="push_h_flat"),

    Exercise(id="incline_bb", name="Développé incliné barre", muscle_primary=MG.CHEST,
             muscle_secondary=[MG.TRICEPS, MG.SHOULDERS], pattern=MP.PUSH_HORIZONTAL,
             equipment=[EQ.BARBELL, EQ.BENCH], difficulty=3, equivalence_group="push_h_incline"),
    Exercise(id="incline_db", name="Développé incliné haltères", muscle_primary=MG.CHEST,
             muscle_secondary=[MG.TRICEPS, MG.SHOULDERS], pattern=MP.PUSH_HORIZONTAL,
             equipment=[EQ.DUMBBELL, EQ.BENCH], difficulty=3, equivalence_group="push_h_incline"),
    Exercise(id="incline_machine", name="Développé incliné machine", muscle_primary=MG.CHEST,
             muscle_secondary=[MG.TRICEPS], pattern=MP.PUSH_HORIZONTAL,
             equipment=[EQ.MACHINE], difficulty=1, equivalence_group="push_h_incline"),

    # ── Push Vertical ────────────────────────────────────────────────────
    Exercise(id="ohp_bb", name="Développé militaire barre", muscle_primary=MG.SHOULDERS,
             muscle_secondary=[MG.TRICEPS], pattern=MP.PUSH_VERTICAL,
             equipment=[EQ.BARBELL], difficulty=3, equivalence_group="push_v"),
    Exercise(id="ohp_db", name="Développé militaire haltères", muscle_primary=MG.SHOULDERS,
             muscle_secondary=[MG.TRICEPS], pattern=MP.PUSH_VERTICAL,
             equipment=[EQ.DUMBBELL], difficulty=2, equivalence_group="push_v"),
    Exercise(id="ohp_machine", name="Machine épaules", muscle_primary=MG.SHOULDERS,
             muscle_secondary=[MG.TRICEPS], pattern=MP.PUSH_VERTICAL,
             equipment=[EQ.MACHINE], difficulty=1, equivalence_group="push_v"),

    Exercise(id="lateral_raise", name="Élévations latérales", muscle_primary=MG.SHOULDERS,
             pattern=MP.ISOLATION_SHOULDERS,
             equipment=[EQ.DUMBBELL], difficulty=1, equivalence_group="lateral"),
    Exercise(id="lateral_cable", name="Élévations latérales câble", muscle_primary=MG.SHOULDERS,
             pattern=MP.ISOLATION_SHOULDERS,
             equipment=[EQ.CABLE], difficulty=1, equivalence_group="lateral"),

    Exercise(id="dips", name="Dips", muscle_primary=MG.TRICEPS,
             muscle_secondary=[MG.CHEST, MG.SHOULDERS], pattern=MP.PUSH_HORIZONTAL,
             equipment=[EQ.BODYWEIGHT], difficulty=3, equivalence_group="dip_tri"),
    Exercise(id="tri_pushdown", name="Extensions triceps poulie", muscle_primary=MG.TRICEPS,
             pattern=MP.ISOLATION_ARMS,
             equipment=[EQ.CABLE], difficulty=1, equivalence_group="tri_iso"),
    Exercise(id="tri_overhead_db", name="Extension triceps haltère au-dessus", muscle_primary=MG.TRICEPS,
             pattern=MP.ISOLATION_ARMS,
             equipment=[EQ.DUMBBELL], difficulty=2, equivalence_group="tri_iso"),

    # ── Pull Vertical ────────────────────────────────────────────────────
    Exercise(id="pullup", name="Tractions", muscle_primary=MG.BACK,
             muscle_secondary=[MG.BICEPS], pattern=MP.PULL_VERTICAL,
             equipment=[EQ.BODYWEIGHT], difficulty=4, equivalence_group="pull_v"),
    Exercise(id="lat_pulldown_wide", name="Tirage poulie haute prise large", muscle_primary=MG.BACK,
             muscle_secondary=[MG.BICEPS], pattern=MP.PULL_VERTICAL,
             equipment=[EQ.CABLE], difficulty=2, equivalence_group="pull_v"),
    Exercise(id="lat_pulldown_close", name="Tirage poulie haute prise serrée", muscle_primary=MG.BACK,
             muscle_secondary=[MG.BICEPS], pattern=MP.PULL_VERTICAL,
             equipment=[EQ.CABLE], difficulty=2, equivalence_group="pull_v"),

    # ── Pull Horizontal ──────────────────────────────────────────────────
    Exercise(id="row_bb", name="Rowing barre", muscle_primary=MG.BACK,
             muscle_secondary=[MG.BICEPS, MG.REAR_DELTS], pattern=MP.PULL_HORIZONTAL,
             equipment=[EQ.BARBELL], difficulty=3, equivalence_group="pull_h"),
    Exercise(id="row_db", name="Rowing un bras haltère", muscle_primary=MG.BACK,
             muscle_secondary=[MG.BICEPS], pattern=MP.PULL_HORIZONTAL,
             equipment=[EQ.DUMBBELL, EQ.BENCH], difficulty=2, equivalence_group="pull_h"),
    Exercise(id="row_cable", name="Rowing câble assis", muscle_primary=MG.BACK,
             muscle_secondary=[MG.BICEPS], pattern=MP.PULL_HORIZONTAL,
             equipment=[EQ.CABLE], difficulty=2, equivalence_group="pull_h"),
    Exercise(id="row_machine", name="Rowing machine", muscle_primary=MG.BACK,
             muscle_secondary=[MG.BICEPS], pattern=MP.PULL_HORIZONTAL,
             equipment=[EQ.MACHINE], difficulty=1, equivalence_group="pull_h"),

    Exercise(id="face_pull", name="Face pull", muscle_primary=MG.REAR_DELTS,
             muscle_secondary=[MG.BACK], pattern=MP.PULL_HORIZONTAL,
             equipment=[EQ.CABLE], difficulty=1, equivalence_group="face_pull"),
    Exercise(id="rear_delt_fly", name="Oiseau haltères", muscle_primary=MG.REAR_DELTS,
             pattern=MP.ISOLATION_SHOULDERS,
             equipment=[EQ.DUMBBELL], difficulty=1, equivalence_group="face_pull"),

    Exercise(id="curl_ez", name="Curl barre EZ", muscle_primary=MG.BICEPS,
             pattern=MP.ISOLATION_ARMS,
             equipment=[EQ.BARBELL], difficulty=1, equivalence_group="curl"),
    Exercise(id="curl_db", name="Curl haltères", muscle_primary=MG.BICEPS,
             pattern=MP.ISOLATION_ARMS,
             equipment=[EQ.DUMBBELL], difficulty=1, equivalence_group="curl"),
    Exercise(id="curl_incline", name="Curl incliné haltères", muscle_primary=MG.BICEPS,
             pattern=MP.ISOLATION_ARMS,
             equipment=[EQ.DUMBBELL, EQ.BENCH], difficulty=2, equivalence_group="curl"),
    Exercise(id="curl_cable", name="Curl poulie basse", muscle_primary=MG.BICEPS,
             pattern=MP.ISOLATION_ARMS,
             equipment=[EQ.CABLE], difficulty=1, equivalence_group="curl"),

    # ── Squat pattern ────────────────────────────────────────────────────
    Exercise(id="squat_bb", name="Squat barre", muscle_primary=MG.QUADS,
             muscle_secondary=[MG.GLUTES, MG.CORE], pattern=MP.SQUAT,
             equipment=[EQ.BARBELL], difficulty=4, equivalence_group="squat"),
    Exercise(id="squat_goblet", name="Squat goblet", muscle_primary=MG.QUADS,
             muscle_secondary=[MG.GLUTES], pattern=MP.SQUAT,
             equipment=[EQ.DUMBBELL], difficulty=2, equivalence_group="squat"),
    Exercise(id="leg_press", name="Leg press", muscle_primary=MG.QUADS,
             muscle_secondary=[MG.GLUTES], pattern=MP.SQUAT,
             equipment=[EQ.MACHINE], difficulty=2, equivalence_group="squat"),
    Exercise(id="hack_squat", name="Hack squat", muscle_primary=MG.QUADS,
             muscle_secondary=[MG.GLUTES], pattern=MP.SQUAT,
             equipment=[EQ.MACHINE], difficulty=2, equivalence_group="squat"),
    Exercise(id="bulgarian_split", name="Squat bulgare", muscle_primary=MG.QUADS,
             muscle_secondary=[MG.GLUTES], pattern=MP.SQUAT,
             equipment=[EQ.DUMBBELL], difficulty=3, equivalence_group="squat_uni"),

    Exercise(id="leg_ext", name="Leg extension", muscle_primary=MG.QUADS,
             pattern=MP.ISOLATION_LEGS,
             equipment=[EQ.MACHINE], difficulty=1, equivalence_group="quad_iso"),
    Exercise(id="sissy_squat", name="Sissy squat", muscle_primary=MG.QUADS,
             pattern=MP.ISOLATION_LEGS,
             equipment=[EQ.BODYWEIGHT], difficulty=3, equivalence_group="quad_iso"),

    # ── Hinge pattern ────────────────────────────────────────────────────
    Exercise(id="rdl", name="Soulevé de terre roumain", muscle_primary=MG.HAMSTRINGS,
             muscle_secondary=[MG.GLUTES, MG.BACK], pattern=MP.HINGE,
             equipment=[EQ.BARBELL], difficulty=3, equivalence_group="hinge"),
    Exercise(id="rdl_db", name="RDL haltères", muscle_primary=MG.HAMSTRINGS,
             muscle_secondary=[MG.GLUTES], pattern=MP.HINGE,
             equipment=[EQ.DUMBBELL], difficulty=2, equivalence_group="hinge"),
    Exercise(id="good_morning", name="Good morning", muscle_primary=MG.HAMSTRINGS,
             muscle_secondary=[MG.GLUTES, MG.BACK], pattern=MP.HINGE,
             equipment=[EQ.BARBELL], difficulty=3, equivalence_group="hinge"),
    Exercise(id="hyperextension", name="Hyperextension", muscle_primary=MG.HAMSTRINGS,
             muscle_secondary=[MG.GLUTES, MG.BACK], pattern=MP.HINGE,
             equipment=[EQ.BODYWEIGHT], difficulty=1, equivalence_group="hinge"),

    Exercise(id="hip_thrust", name="Hip thrust", muscle_primary=MG.GLUTES,
             muscle_secondary=[MG.HAMSTRINGS], pattern=MP.HINGE,
             equipment=[EQ.BARBELL, EQ.BENCH], difficulty=2, equivalence_group="glute_dom"),
    Exercise(id="hip_thrust_db", name="Hip thrust haltère", muscle_primary=MG.GLUTES,
             muscle_secondary=[MG.HAMSTRINGS], pattern=MP.HINGE,
             equipment=[EQ.DUMBBELL, EQ.BENCH], difficulty=2, equivalence_group="glute_dom"),

    Exercise(id="leg_curl", name="Leg curl allongé", muscle_primary=MG.HAMSTRINGS,
             pattern=MP.ISOLATION_LEGS,
             equipment=[EQ.MACHINE], difficulty=1, equivalence_group="ham_iso"),
    Exercise(id="nordic_curl", name="Nordic curl", muscle_primary=MG.HAMSTRINGS,
             pattern=MP.ISOLATION_LEGS,
             equipment=[EQ.BODYWEIGHT], difficulty=5, equivalence_group="ham_iso"),
]


class ExerciseCatalog:
    """Read-only exercise catalog with lookup and substitution logic."""

    def __init__(self):
        self._by_id: dict[str, Exercise] = {ex.id: ex for ex in _CATALOG}
        self._by_group: dict[str, list[Exercise]] = {}
        for ex in _CATALOG:
            self._by_group.setdefault(ex.equivalence_group, []).append(ex)

    def get(self, exercise_id: str) -> Exercise | None:
        return self._by_id.get(exercise_id)

    def all(self) -> list[Exercise]:
        return list(self._by_id.values())

    def find_substitute(
        self,
        exercise_id: str,
        unavailable_equipment: list[EQ],
    ) -> Exercise | None:
        """Find a substitute exercise that doesn't require unavailable equipment."""
        original = self._by_id.get(exercise_id)
        if not original:
            return None

        candidates = self._by_group.get(original.equivalence_group, [])
        for candidate in candidates:
            if candidate.id == exercise_id:
                continue
            if not any(eq in unavailable_equipment for eq in candidate.equipment):
                return candidate

        return None

    def find_by_pattern(self, pattern: MP) -> list[Exercise]:
        return [ex for ex in _CATALOG if ex.pattern == pattern]

    def find_by_muscle(self, muscle: MG) -> list[Exercise]:
        return [ex for ex in _CATALOG if ex.muscle_primary == muscle]


# Singleton
exercise_catalog = ExerciseCatalog()
