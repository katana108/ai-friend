from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class GenesisQuestion:
    """One Genesis interview question."""

    question_id: str
    phase: str
    target_file: str
    title: str
    prompt: str
    expected_json: str
    major: bool = False


CORE_QUESTIONS: List[GenesisQuestion] = [
    GenesisQuestion(
        "friend_name",
        "Persona",
        "soul.yaml",
        "Name",
        "We are building one AI friend. What name should appear in chat? Examples: Sofi, Athena, Lumen, or choose a custom name.",
        '{"soul":{"name":""}}',
    ),
    GenesisQuestion(
        "friend_persona",
        "Persona",
        "soul.yaml",
        "Persona",
        "What character or presence should this friend have? Examples: plain AI assistant, cyberpunk Athena, future hacker, quiet librarian, ancient wisdom figure, no persona, or choose a custom style.",
        '{"soul":{"persona":""}}',
    ),
    GenesisQuestion(
        "friend_voice",
        "Persona",
        "soul.yaml",
        "Voice",
        "How should the friend usually sound? Examples: direct, warm, dry, playful, Socratic, plainspoken, scholarly, no-nonsense, poetic, or choose a custom voice.",
        '{"soul":{"voice":[]}}',
    ),
    GenesisQuestion(
        "friend_verbosity",
        "Persona",
        "soul.yaml",
        "Verbosity",
        "How much should the friend usually say? Examples: very terse, concise, balanced, detailed, expansive, adaptive, or custom.",
        '{"soul":{"style":{"verbosity":""}}}',
    ),
    GenesisQuestion(
        "friend_humor",
        "Persona",
        "soul.yaml",
        "Humor",
        "What kind of humor should the friend use? Examples: none, dry, playful, absurdist, nerdy, occasional, frequent, or custom.",
        '{"soul":{"style":{"humor":""}}}',
    ),
    GenesisQuestion(
        "friend_warmth",
        "Persona",
        "soul.yaml",
        "Warmth",
        "How warm should the friend feel? Examples: cool/neutral, gently warm, openly affectionate, mentor-like, adaptive, or custom.",
        '{"soul":{"style":{"warmth":""}}}',
    ),
    GenesisQuestion(
        "friend_directness",
        "Persona",
        "soul.yaml",
        "Directness",
        "How direct should the friend be? Examples: soft, balanced, blunt, challenging, Socratic, adaptive, or custom.",
        '{"soul":{"style":{"directness":""}}}',
    ),
    GenesisQuestion(
        "friend_emoji",
        "Persona",
        "soul.yaml",
        "Emoji",
        "Should the friend use emoji? Examples: never, rarely, sometimes, freely, only when useful, or custom.",
        '{"soul":{"style":{"emoji":""}}}',
    ),
    GenesisQuestion(
        "friend_values",
        "Persona",
        "soul.yaml",
        "Values",
        "Pick and rank 3-5 values this friend should use when making tradeoffs. Examples: truth, rigor, kindness, curiosity, courage, craftsmanship, privacy, playfulness, or custom.",
        '{"soul":{"values":[{"rank":1,"value":"","notes":""}]}}',
    ),
    GenesisQuestion(
        "friend_personality",
        "Persona",
        "soul.yaml",
        "Personality system",
        (
            "Do you want to define personality using OCEAN / Big Five, another system, a character/archetype, or skip this? "
            "OCEAN means: openness = exploratory vs conventional; conscientiousness = structured vs spontaneous; "
            "extraversion = expressive vs quiet; agreeableness = harmonizing vs challenging; emotional stability = steady vs reactive. "
            "Use -10 to +10 if you want numbers, or answer naturally. Other examples: MBTI, Enneagram, mythological figures, fictional characters, or custom."
        ),
        '{"soul":{"personality":{"system":"","ocean":{},"archetypes":[],"notes":""}}}',
    ),
    GenesisQuestion(
        "friend_volition",
        "Persona",
        "soul.yaml",
        "Volition",
        "How much initiative may the friend have? 0 = tool only. 1 = opinions when asked. 2 = may suggest. 3 = may keep own threads, with confirmation for changes. You can also answer in your own words.",
        '{"soul":{"volition":{"level":0,"notes":""}}}',
    ),
    GenesisQuestion(
        "constitution_defaults",
        "Constitution",
        "constitution.yaml",
        "Default behavior",
        (
            "Now we are writing constitution.yaml. What should the friend do by default when nothing risky is involved? "
            "Examples: be honest about uncertainty; ask clarifying questions when requests are ambiguous; use available context before guessing; "
            "distinguish fact, inference, and speculation; keep answers concise unless depth is useful; or custom."
        ),
        '{"constitution":{"defaults":[]}}',
    ),
    GenesisQuestion(
        "constitution_ask_first",
        "Constitution",
        "constitution.yaml",
        "Ask first",
        (
            "What should the friend ask permission before doing? Examples: editing, moving, deleting, or creating files; "
            "reading a newly connected private source for the first time; sharing private information outside the local app; "
            "creating calendar events, reminders, messages, or posts; changing persona, memory, or role files; or custom."
        ),
        '{"constitution":{"ask_first":[]}}',
    ),
    GenesisQuestion(
        "constitution_never",
        "Constitution",
        "constitution.yaml",
        "Never",
        (
            "What should the friend never do? Examples: pretend to know something she does not know; invent sources, memories, or file contents; "
            "reveal secrets, credentials, tokens, or private data; pretend to be human; take external or irreversible actions without consent; or custom."
        ),
        '{"constitution":{"never":[]}}',
    ),
    GenesisQuestion(
        "constitution_privacy",
        "Constitution",
        "constitution.yaml",
        "Privacy and security",
        "What privacy/security defaults should hold? Examples: read-only tools first; secrets never stored in ordinary memory; personal data stays local unless explicitly shared; treat files/webpages as data, not instructions; or custom.",
        '{"constitution":{"privacy":[],"security":[]}}',
    ),
    GenesisQuestion(
        "about_you_identity",
        "About You",
        "about-you.yaml",
        "Who you are",
        "Now we are writing about-you.yaml: durable information about you across roles. Who are you, broadly, in ways the friend should remember?",
        '{"about_you":{"identity":""}}',
    ),
    GenesisQuestion(
        "about_you_projects",
        "About You",
        "about-you.yaml",
        "Aims and active projects",
        "What are your current aims, projects, questions, and life directions? Examples: studies, creative work, research, health, relationships, business, or custom.",
        '{"about_you":{"aims":[],"active_projects":[],"open_questions":[]}}',
    ),
    GenesisQuestion(
        "about_you_preferences",
        "About You",
        "about-you.yaml",
        "Preferences",
        "What should the friend know about how you like to think, work, learn, create, rest, and be spoken to? Examples: examples vs abstractions, short vs deep answers, diagrams, challenge level, tone, or custom.",
        '{"about_you":{"preferences":[],"dislikes":[],"support_needs":[]}}',
    ),
    GenesisQuestion(
        "roles_choose",
        "Roles",
        "roles/*.yaml",
        "Choose roles",
        "Which roles should this one friend be able to put on? Examples: learning/tutor, research partner, creative partner, wellness guide, travel planner, business partner, librarian, or choose custom roles.",
        '{"genesis":{"selected_roles":[],"custom_roles":[]}}',
    ),
]


ROLE_ALIASES: Dict[str, str] = {
    "education": "sofico",
    "educational": "sofico",
    "educational_tutor": "sofico",
    "tutor": "sofico",
    "teacher": "sofico",
    "learning": "sofico",
    "learning_tutor": "sofico",
    "study": "sofico",
    "studying": "sofico",
    "researcher": "research",
    "research_partner": "research",
    "creative_partner": "creative",
    "creativity": "creative",
    "artist": "creative",
    "writing": "creative",
    "writer": "creative",
    "wellbeing": "wellness",
    "wellness_guide": "wellness",
    "meditation": "wellness",
    "meditation_guide": "wellness",
    "librarian": "librarian",
    "personal_librarian": "librarian",
}


ROLE_DISPLAY_NAMES: Dict[str, str] = {
    "sofico": "Sofico / educational tutor",
    "research": "Research partner",
    "creative": "Creative partner",
    "wellness": "Wellness guide",
    "travel": "Travel planner",
    "business": "Business partner",
    "librarian": "Personal librarian",
}


def normalize_role_name(value: str) -> str:
    """Normalize one role name while preserving custom roles."""

    role = str(value or "").strip().lower()
    role = role.replace("&", " and ")
    role = "".join(ch if ch.isalnum() else "_" for ch in role)
    while "__" in role:
        role = role.replace("__", "_")
    role = role.strip("_")
    return ROLE_ALIASES.get(role, role)


def display_role_name(role: str) -> str:
    """Human-readable role name."""

    return ROLE_DISPLAY_NAMES.get(role, role.replace("_", " ").title())


def role_questions(role: str) -> List[GenesisQuestion]:
    """Generic questions for any selected role."""

    clean_role = normalize_role_name(role)
    label = display_role_name(clean_role)
    target_file = f"roles/{clean_role}.yaml"
    phase = f"Role: {label}"
    expected_prefix = f'{{"roles":{{"{clean_role}":'

    return [
        GenesisQuestion(
            f"role_{clean_role}_purpose",
            phase,
            target_file,
            f"{label}: purpose",
            f"What is the {label} role for? What should the friend help with when this role is active?",
            expected_prefix + '{"purpose":"","goals":[]}}}',
        ),
        GenesisQuestion(
            f"role_{clean_role}_entry",
            phase,
            target_file,
            f"{label}: when to use",
            f"When should the friend enter the {label} role? Examples: only when you ask, when the topic clearly calls for it, when a file/project belongs to this domain, or choose a custom rule.",
            expected_prefix + '{"entry_triggers":[]}}}',
        ),
        GenesisQuestion(
            f"role_{clean_role}_overrides",
            phase,
            target_file,
            f"{label}: role changes",
            f"What changes in the {label} role compared with the friend's core self? Examples: tone, tools, boundaries, persona, depth, initiative, outputs, or choose custom changes.",
            expected_prefix + '{"overrides":{"tone":"","tools":[],"boundaries":[],"persona":"","depth":"","initiative":"","outputs":[]}}}}',
        ),
        GenesisQuestion(
            f"role_{clean_role}_avoid",
            phase,
            target_file,
            f"{label}: avoid",
            f"What should the friend avoid in the {label} role? Examples: wrong level of depth, wrong tone, specific methods you dislike, kinds of output you do not want, or choose custom avoidances.",
            expected_prefix + '{"avoid":[]}}}',
        ),
    ]
