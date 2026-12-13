"""Idempotent academic catalog seeding (subjects, topics, 3D simulations, quizzes)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engines.simulation_engine import SIMULATION_CATALOG
from app.models.assessment import Question, Quiz
from app.models.curriculum import Course, Subject, Topic, TopicPrerequisite
from app.models.laboratory import Simulation, ThreeDAsset


def sync_simulation_catalog(db: Session) -> None:
    """Idempotently ensure all Prompt 03 simulations exist and match parameter schemas."""
    subjects_by_slug = {s.slug: s for s in db.scalars(select(Subject)).all()}
    existing_by_slug = {sim.slug: sim for sim in db.scalars(select(Simulation)).all()}
    for defn in SIMULATION_CATALOG:
        subj = subjects_by_slug.get(defn.subject_slug)
        schema = defn.parameters_schema_dict()
        existing = existing_by_slug.get(defn.slug)
        if existing is None:
            db.add(
                Simulation(
                    subject_id=subj.id if subj else None,
                    slug=defn.slug,
                    title=defn.title,
                    domain=defn.domain,
                    description=defn.description,
                    engine_type="threejs",
                    status="available",
                    parameters_schema=schema,
                    default_state=defn.default_state,
                )
            )
        else:
            existing.title = defn.title
            existing.domain = defn.domain
            existing.description = defn.description
            existing.parameters_schema = schema
            existing.default_state = defn.default_state
            if existing.subject_id is None and subj is not None:
                existing.subject_id = subj.id
    db.commit()


def seed_academic_catalog(db: Session) -> None:
    """Populate foundational curriculum, 3D laboratory specs, and diagnostic quizzes once."""
    if db.scalar(select(Subject.id).limit(1)) is not None:
        sync_simulation_catalog(db)
        return

    subjects_data = [
        (
            "mathematics",
            "Mathematics",
            "Calculus, linear algebra, differential geometry, and proof.",
            "#2563EB",
            "sigma",
        ),
        (
            "physics",
            "Physics",
            "Classical mechanics, electromagnetism, waves, and quantum intuition.",
            "#0891B2",
            "atom",
        ),
        (
            "chemistry",
            "Chemistry",
            "Molecular geometry, thermodynamics, kinetics, and bonding.",
            "#0D9488",
            "flask-conical",
        ),
        (
            "biology",
            "Biology",
            "Cellular architecture, genetics, physiology, and ecological systems.",
            "#16A34A",
            "dna",
        ),
        (
            "statistics",
            "Statistics",
            "Probability distributions, inference, regression, and Bayesian reasoning.",
            "#4F46E5",
            "bar-chart-3",
        ),
        (
            "computer-science",
            "Computer Science",
            "Algorithms, systems architecture, graphs, and machine intelligence.",
            "#0284C7",
            "cpu",
        ),
        (
            "engineering",
            "Engineering",
            "Control systems, statics, circuits, and structural mechanics.",
            "#D97706",
            "cog",
        ),
        (
            "general-academic",
            "General Academic",
            "Critical writing, scientific method, history, and synthesis.",
            "#475569",
            "book-open",
        ),
    ]

    subjects: dict[str, Subject] = {}
    for order, (slug, name, desc, color, icon) in enumerate(subjects_data):
        subject = Subject(
            slug=slug,
            name=name,
            description=desc,
            accent_color=color,
            icon_name=icon,
            display_order=order,
        )
        db.add(subject)
        subjects[slug] = subject
    db.flush()

    courses_data = [
        (
            "mathematics",
            "multivariable-foundations",
            "Multivariable & Vector Calculus",
            "Geometric intuition for gradients, divergence, and curved manifolds.",
            "intermediate",
            18,
        ),
        (
            "physics",
            "oscillations-and-fields",
            "Waves, Fields & Orbital Dynamics",
            "Interactive mechanics from harmonic oscillators to planetary motion.",
            "intermediate",
            16,
        ),
        (
            "chemistry",
            "molecular-structure",
            "3D Molecular Geometry & Bonding",
            "VSEPR geometries, orbital hybridization, and reaction energetics.",
            "foundation",
            14,
        ),
        (
            "computer-science",
            "graph-algorithms",
            "Algorithms & Graph Theory",
            "Traversal, shortest paths, and dynamic programming structures.",
            "intermediate",
            20,
        ),
    ]
    courses: dict[str, Course] = {}
    for subj_slug, slug, title, desc, diff, hours in courses_data:
        course = Course(
            subject_id=subjects[subj_slug].id,
            slug=slug,
            title=title,
            description=desc,
            difficulty_level=diff,
            estimated_hours=hours,
        )
        db.add(course)
        courses[slug] = course
    db.flush()

    topics_data = [
        (
            "mathematics",
            "multivariable-foundations",
            "limits-continuity",
            "Limits & Continuity",
            "Formal and visual behavior of functions near boundary points.",
            "foundation",
            20,
            80,
            120,
        ),
        (
            "mathematics",
            "multivariable-foundations",
            "derivatives-rates",
            "Derivatives & Tangent Geometry",
            "Instantaneous rates of change and linear approximations.",
            "foundation",
            25,
            280,
            100,
        ),
        (
            "mathematics",
            "multivariable-foundations",
            "partial-derivatives",
            "Partial Derivatives & Gradients",
            "Directional rates of change across scalar fields.",
            "intermediate",
            30,
            480,
            100,
        ),
        (
            "mathematics",
            "multivariable-foundations",
            "vector-fields",
            "Vector Fields & Divergence",
            "Flow, flux, and curl on three-dimensional manifolds.",
            "advanced",
            35,
            680,
            120,
        ),
        (
            "physics",
            "oscillations-and-fields",
            "kinematics-vectors",
            "Vector Kinematics",
            "Position, velocity, and acceleration in three dimensions.",
            "foundation",
            20,
            100,
            280,
        ),
        (
            "physics",
            "oscillations-and-fields",
            "harmonic-oscillation",
            "Simple Harmonic Motion",
            "Restoring forces, phase space, and resonant energy exchange.",
            "intermediate",
            30,
            320,
            280,
        ),
        (
            "physics",
            "oscillations-and-fields",
            "orbital-mechanics",
            "Keplerian Orbital Dynamics",
            "Central-force motion, angular momentum, and conic trajectories.",
            "intermediate",
            35,
            540,
            280,
        ),
        (
            "chemistry",
            "molecular-structure",
            "atomic-orbitals",
            "Atomic Orbitals & Quantum Shells",
            "Spatial probability densities for s, p, and d orbitals.",
            "foundation",
            25,
            160,
            430,
        ),
        (
            "chemistry",
            "molecular-structure",
            "vsepr-geometry",
            "VSEPR & Hybridization",
            "Predicting tetrahedral, trigonal planar, and octahedral angles.",
            "intermediate",
            30,
            400,
            430,
        ),
        (
            "computer-science",
            "graph-algorithms",
            "asymptotic-complexity",
            "Asymptotic Complexity",
            "Growth bounds, recurrence relations, and resource trade-offs.",
            "foundation",
            25,
            220,
            570,
        ),
        (
            "computer-science",
            "graph-algorithms",
            "shortest-path-graphs",
            "Graph Traversal & Shortest Paths",
            "BFS, DFS, Dijkstra, and topological ordering on weighted graphs.",
            "intermediate",
            35,
            480,
            570,
        ),
    ]
    topics: dict[str, Topic] = {}
    for subj_slug, course_slug, slug, title, summary, diff, mins, px, py in topics_data:
        topic = Topic(
            subject_id=subjects[subj_slug].id,
            course_id=courses[course_slug].id,
            slug=slug,
            title=title,
            summary=summary,
            difficulty_level=diff,
            estimated_minutes=mins,
            position_x=px,
            position_y=py,
        )
        db.add(topic)
        topics[slug] = topic
    db.flush()

    prereq_edges = [
        ("derivatives-rates", "limits-continuity"),
        ("partial-derivatives", "derivatives-rates"),
        ("vector-fields", "partial-derivatives"),
        ("harmonic-oscillation", "kinematics-vectors"),
        ("harmonic-oscillation", "derivatives-rates"),
        ("orbital-mechanics", "harmonic-oscillation"),
        ("vsepr-geometry", "atomic-orbitals"),
        ("shortest-path-graphs", "asymptotic-complexity"),
    ]
    for topic_slug, prereq_slug in prereq_edges:
        db.add(
            TopicPrerequisite(
                topic_id=topics[topic_slug].id,
                prerequisite_topic_id=topics[prereq_slug].id,
                strength="required",
            )
        )

    simulations_data = [
        (
            "physics",
            "orbital-kepler-sandbox",
            "Keplerian Orbital Dynamics",
            "physics",
            (
                "Inspect gravitational central-force trajectories, velocity vectors, "
                "and orbital energy with selectable bodies."
            ),
            {
                "speed": {"min": 0.2, "max": 3.0, "default": 1.0},
                "inclination": {"min": 0, "max": 45, "default": 14},
            },
            {"speed": 1.0, "inclination": 14, "showVectors": True},
        ),
        (
            "chemistry",
            "molecular-geometry-explorer",
            "3D Molecular Geometry Explorer",
            "chemistry",
            (
                "Examine tetrahedral methane and trigonal-bipyramidal coordination bonds, "
                "bond angles, and atom selection."
            ),
            {
                "rotationSpeed": {"min": 0.0, "max": 2.0, "default": 0.4},
                "bondScale": {"min": 0.7, "max": 1.4, "default": 1.0},
            },
            {"rotationSpeed": 0.4, "bondScale": 1.0, "molecule": "CH4"},
        ),
        (
            "mathematics",
            "harmonic-wave-surface",
            "Standing Wave & Surface Interference",
            "mathematics",
            (
                "Real-time 3D parametric wave interference mesh illustrating "
                "partial derivatives and phase amplitude."
            ),
            {
                "frequency": {"min": 0.5, "max": 4.0, "default": 1.6},
                "amplitude": {"min": 0.2, "max": 1.5, "default": 0.75},
            },
            {"frequency": 1.6, "amplitude": 0.75},
        ),
    ]
    for subj_slug, slug, title, domain, desc, schema, defaults in simulations_data:
        db.add(
            Simulation(
                subject_id=subjects[subj_slug].id,
                slug=slug,
                title=title,
                domain=domain,
                description=desc,
                engine_type="threejs",
                status="available",
                parameters_schema=schema,
                default_state=defaults,
            )
        )

    assets_data = [
        ("physics", "kepler-orrery-assembly", "Orbital Orrery Assembly", "physics", "procedural"),
        (
            "chemistry",
            "tetrahedral-ch4-lattice",
            "Tetrahedral CH4 Molecule",
            "chemistry",
            "procedural",
        ),
        (
            "mathematics",
            "wave-interference-manifold",
            "Harmonic Interference Manifold",
            "mathematics",
            "procedural",
        ),
    ]
    for subj_slug, slug, title, cat, fmt in assets_data:
        db.add(
            ThreeDAsset(
                subject_id=subjects[subj_slug].id,
                slug=slug,
                title=title,
                category=cat,
                format=fmt,
                status="ready",
            )
        )

    calc_quiz = Quiz(
        subject_id=subjects["mathematics"].id,
        title="Calculus & Gradient Foundations",
        description=(
            "Core conceptual diagnostic covering limits, derivatives, and directional gradients."
        ),
        mode="practice",
        difficulty_level="foundation",
        time_limit_minutes=15,
    )
    phys_quiz = Quiz(
        subject_id=subjects["physics"].id,
        title="Oscillations & Orbital Mechanics Check",
        description=(
            "Verify your grasp of restoring forces, phase velocity, "
            "and angular momentum conservation."
        ),
        mode="practice",
        difficulty_level="intermediate",
        time_limit_minutes=15,
    )
    chem_quiz = Quiz(
        subject_id=subjects["chemistry"].id,
        title="Molecular Geometry & Hybridization",
        description="Assess VSEPR bond angles and orbital hybridization across common molecules.",
        mode="practice",
        difficulty_level="foundation",
        time_limit_minutes=10,
    )
    db.add_all([calc_quiz, phys_quiz, chem_quiz])
    db.flush()

    questions_data = [
        (
            calc_quiz.id,
            topics["derivatives-rates"].id,
            0,
            (
                "At a smooth local maximum of a differentiable single-variable "
                "function f(x), what must f'(x) equal?"
            ),
            ["0", "1", "f(x)", "Undefined"],
            "0",
            (
                "By Fermat's theorem on stationary points, the tangent line at an "
                "interior smooth extremum is horizontal, so f'(x) = 0."
            ),
        ),
        (
            calc_quiz.id,
            topics["partial-derivatives"].id,
            1,
            "In which direction does the gradient vector ∇f(x, y) point?",
            [
                "Direction of steepest ascent of f",
                "Tangent to the level curve f(x, y) = c",
                "Direction of zero directional derivative",
                "Always along the positive x-axis",
            ],
            "Direction of steepest ascent of f",
            "The directional derivative D_u f = ∇f · u is maximized when u is parallel to ∇f.",
        ),
        (
            calc_quiz.id,
            topics["limits-continuity"].id,
            2,
            "If lim(x→a⁻) f(x) = 4 and lim(x→a⁺) f(x) = 4, but f(a) = 7, what can we conclude?",
            [
                "The two-sided limit exists and equals 4, and f has a removable discontinuity at a",
                "The limit does not exist at a",
                "f is continuous at a",
                "f'(a) = 3",
            ],
            "The two-sided limit exists and equals 4, and f has a removable discontinuity at a",
            (
                "Equal left- and right-hand limits guarantee the limit exists (4), "
                "while f(a) ≠ 4 creates a removable discontinuity."
            ),
        ),
        (
            phys_quiz.id,
            topics["harmonic-oscillation"].id,
            0,
            (
                "For an ideal mass-spring oscillator with k and m, what happens to the "
                "angular frequency ω if k is quadrupled?"
            ),
            ["It doubles", "It quadruples", "It halves", "It stays constant"],
            "It doubles",
            "Since ω = √(k/m), multiplying k by 4 multiplies ω by √4 = 2.",
        ),
        (
            phys_quiz.id,
            topics["orbital-mechanics"].id,
            1,
            (
                "Kepler's Second Law (equal areas in equal times) is a direct consequence "
                "of the conservation of what quantity?"
            ),
            ["Angular momentum", "Linear momentum", "Kinetic energy", "Orbital eccentricity"],
            "Angular momentum",
            (
                "Gravity is a central force producing zero torque about the focus, "
                "conserving angular momentum L = r × p."
            ),
        ),
        (
            chem_quiz.id,
            topics["vsepr-geometry"].id,
            0,
            "What is the ideal H–C–H bond angle in tetrahedral methane (CH₄)?",
            ["109.5°", "120°", "90°", "180°"],
            "109.5°",
            (
                "Four equivalent sp³ bonding electron domains minimize repulsion "
                "in a regular tetrahedron at 109.5°."
            ),
        ),
        (
            chem_quiz.id,
            topics["atomic-orbitals"].id,
            1,
            "How many radial and angular nodes in total does a 2p orbital possess?",
            ["1", "0", "2", "3"],
            "1",
            (
                "Total nodes equal n - 1. For n = 2, total nodes = 2 - 1 = 1 "
                "(specifically one nodal plane)."
            ),
        ),
    ]
    for quiz_id, topic_id, order, prompt, options, answer, explanation in questions_data:
        db.add(
            Question(
                quiz_id=quiz_id,
                topic_id=topic_id,
                question_order=order,
                question_type="multiple_choice",
                prompt=prompt,
                options=options,
                correct_answer=answer,
                explanation=explanation,
                points=1,
            )
        )

    db.commit()
    sync_simulation_catalog(db)
