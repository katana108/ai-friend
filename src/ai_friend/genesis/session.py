from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional

import yaml

from ai_friend.config import has_api_key
from ai_friend.llm import complete_text, parse_json_object
from ai_friend.storage.local_store import LocalStore, now_iso

from .questions import CORE_QUESTIONS, GenesisQuestion, normalize_role_name, role_questions


def deep_merge(base: Dict[str, Any], patch: Dict[str, Any]) -> Dict[str, Any]:
    """Merge nested dictionaries without deleting existing fields."""

    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def blank_draft() -> Dict[str, Any]:
    """Return a fresh Genesis draft."""

    return {
        "soul": {},
        "constitution": {},
        "about_you": {},
        "roles": {},
        "genesis": {},
    }


def json_patch_to_nested(patch: Any) -> Dict[str, Any]:
    """Accept JSON Patch-style model output and convert it to nested data.

    The model sometimes returns {"op": "add", "path": "/soul/name",
    "value": "Sofi"} despite being asked for nested JSON. This adapter makes
    that recoverable instead of silently losing the answer.
    """

    if isinstance(patch, list):
        merged: Dict[str, Any] = {}
        for item in patch:
            deep_merge(merged, json_patch_to_nested(item))
        return merged
    if not isinstance(patch, dict):
        return {}
    if {"op", "path", "value"}.issubset(patch.keys()):
        path = str(patch.get("path") or "").strip("/")
        if not path:
            return {}
        parts = [part.replace("~1", "/").replace("~0", "~") for part in path.split("/") if part]
        root: Dict[str, Any] = {}
        cursor = root
        for part in parts[:-1]:
            next_value: Dict[str, Any] = {}
            cursor[part] = next_value
            cursor = next_value
        cursor[parts[-1]] = patch.get("value")
        return root

    normalized: Dict[str, Any] = {}
    for key, value in patch.items():
        if isinstance(value, dict):
            normalized[key] = json_patch_to_nested(value) or value
        elif isinstance(value, list):
            normalized[key] = [
                json_patch_to_nested(item) if isinstance(item, dict) and {"op", "path", "value"}.issubset(item.keys()) else item
                for item in value
            ]
        else:
            normalized[key] = value
    return normalized


def render_markdown(title: str, data: Dict[str, Any]) -> str:
    """Render a readable Markdown mirror for a YAML file."""

    body = yaml.safe_dump(data, sort_keys=False, allow_unicode=False).strip()
    return f"# {title}\n\n```yaml\n{body}\n```\n"


class GenesisSession:
    """Conversational builder for soul, constitution, about-you, and roles."""

    state_file = "genesis/state.yaml"

    def __init__(self, store: LocalStore):
        self.store = store

    def load_state(self) -> Dict[str, Any]:
        state = self.store.read_yaml(self.state_file)
        if state:
            return state
        return {
            "schema_version": 1,
            "status": "not_started",
            "question_index": 0,
            "selected_roles": [],
            "answers": [],
            "draft": blank_draft(),
        }

    def save_state(self, state: Dict[str, Any]) -> None:
        self.store.write_yaml(self.state_file, state)

    def start(self) -> Dict[str, Any]:
        state = self.load_state()
        if state.get("status") == "not_started":
            state["status"] = "in_progress"
            state["started_at"] = now_iso()
            self.save_state(state)
        return state

    def reset(self) -> Dict[str, Any]:
        state = {
            "schema_version": 1,
            "status": "in_progress",
            "question_index": 0,
            "selected_roles": [],
            "answers": [],
            "draft": {
                **blank_draft(),
            },
            "started_at": now_iso(),
        }
        self.save_state(state)
        return state

    def questions_for_state(self, state: Optional[Dict[str, Any]] = None) -> List[GenesisQuestion]:
        current = state or self.load_state()
        questions = list(CORE_QUESTIONS)
        for role in current.get("selected_roles", []) or []:
            questions.extend(role_questions(role))
        return questions

    def current_question(self, state: Optional[Dict[str, Any]] = None) -> Optional[GenesisQuestion]:
        current = state or self.load_state()
        if current.get("status") == "not_started":
            return None
        questions = self.questions_for_state(current)
        index = int(current.get("question_index", 0) or 0)
        if index >= len(questions):
            return None
        return questions[index]

    def progress(self, state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current = state or self.load_state()
        total = len(self.questions_for_state(current))
        done = min(int(current.get("question_index", 0) or 0), total)
        return {"done": done, "total": total, "fraction": done / total if total else 0.0}

    def answer_current(self, answer: str) -> Dict[str, Any]:
        state = self.start()
        question = self.current_question(state)
        if question is None:
            return {"ok": False, "message": "No active Genesis question."}

        answer = (answer or "").strip()
        if not answer:
            return {"ok": False, "message": "Write an answer first, or skip this question."}

        patch = json_patch_to_nested(self._interpret_answer(question, answer, state))
        draft = deepcopy(state.get("draft", {}))
        deep_merge(draft, patch)
        state["draft"] = draft

        if question.question_id == "roles_choose":
            selected = self._selected_roles_from_patch(patch, answer)
            state["selected_roles"] = selected

        state.setdefault("answers", []).append(
            {
                "created_at": now_iso(),
                "question_id": question.question_id,
                "phase": question.phase,
                "title": question.title,
                "answer": answer,
                "patch": patch,
                "llm_interpreted": has_api_key(),
            }
        )
        state["question_index"] = int(state.get("question_index", 0) or 0) + 1
        self.save_state(state)
        return {"ok": True, "message": f"Saved: {question.title}"}

    def previous_question(self) -> Dict[str, Any]:
        """Go back one answer and rebuild the draft without stale fields."""

        state = self.load_state()
        index = int(state.get("question_index", 0) or 0)
        if index <= 0:
            return {"ok": False, "message": "Already at the first Genesis question."}
        answers = list(state.get("answers", []) or [])
        if answers:
            answers.pop()
        state["answers"] = answers
        state["question_index"] = index - 1
        self._rebuild_state_from_answers(state)
        self.save_state(state)
        return {"ok": True, "message": "Moved back one question."}

    def skip_current(self) -> Dict[str, Any]:
        state = self.start()
        question = self.current_question(state)
        if question is None:
            return {"ok": False, "message": "No active Genesis question."}
        state.setdefault("answers", []).append(
            {
                "created_at": now_iso(),
                "question_id": question.question_id,
                "phase": question.phase,
                "title": question.title,
                "answer": "",
                "skipped": True,
            }
        )
        state["question_index"] = int(state.get("question_index", 0) or 0) + 1
        self.save_state(state)
        return {"ok": True, "message": f"Skipped: {question.title}"}

    def rebuild_draft_from_answers(self) -> Dict[str, Any]:
        """Repair the current draft/files from saved answer history."""

        state = self.load_state()
        self._rebuild_state_from_answers(state)
        self.save_state(state)
        return {"ok": True, "message": "Rebuilt Genesis draft from saved answers."}

    def finalize(self) -> Dict[str, Any]:
        state = self.load_state()
        draft = state.get("draft", {}) or {}
        written: List[str] = []

        for key, yaml_name, title in [
            ("soul", "soul.yaml", "Soul"),
            ("constitution", "constitution.yaml", "Constitution"),
            ("about_you", "about-you.yaml", "About You"),
        ]:
            data = draft.get(key, {}) or {}
            if data:
                path = self.store.write_yaml(yaml_name, data)
                written.append(str(path))
                md_name = yaml_name.replace(".yaml", ".md")
                written.append(str(self.store.write_text(md_name, render_markdown(title, data))))

        roles = draft.get("roles", {}) or {}
        for role_name, role_data in roles.items():
            if not isinstance(role_data, dict) or not role_data:
                continue
            role_yaml = f"roles/{role_name}.yaml"
            role_md = f"roles/{role_name}.md"
            written.append(str(self.store.write_yaml(role_yaml, role_data)))
            written.append(str(self.store.write_text(role_md, render_markdown(f"Role: {role_name}", role_data))))

        state["status"] = "finalized"
        state["finalized_at"] = now_iso()
        self.save_state(state)
        return {"ok": True, "message": "Genesis files written.", "written": written}

    def render_preview(self, state: Optional[Dict[str, Any]] = None) -> str:
        current = state or self.load_state()
        draft = current.get("draft", {}) or {}
        return "```yaml\n" + yaml.safe_dump(draft, sort_keys=False, allow_unicode=False).strip() + "\n```"

    def _interpret_answer(
        self,
        question: GenesisQuestion,
        answer: str,
        state: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not has_api_key():
            return {
                "genesis_notes": {
                    question.question_id: {
                        "target_file": question.target_file,
                        "answer": answer,
                    }
                }
            }

        system = (
            "You are the Genesis interpreter for a configurable AI friend. "
            "Convert the user's natural-language answer into compact nested JSON. "
            "Preserve the user's intent and wording. Do not invent preferences. "
            "Return JSON only. No markdown. "
            "Never return JSON Patch. Never use keys named op, path, or value unless the expected schema explicitly asks for them. "
            "The top-level keys must be one or more of: soul, constitution, about_you, roles, genesis, genesis_notes."
        )
        user = (
            f"Question phase: {question.phase}\n"
            f"Target file: {question.target_file}\n"
            f"Question title: {question.title}\n"
            f"Question prompt: {question.prompt}\n"
            f"Expected JSON shape: {question.expected_json}\n"
            f"Current draft JSON-like data:\n{state.get('draft', {})}\n\n"
            f"User answer:\n{answer}\n"
        )
        try:
            parsed = parse_json_object(
                complete_text(system=system, user=user, max_tokens=700, temperature=0.0)
            )
        except Exception:
            parsed = {}

        if parsed:
            return parsed
        return {
            "genesis_notes": {
                question.question_id: {
                    "target_file": question.target_file,
                    "answer": answer,
                }
            }
        }

    def _selected_roles_from_patch(self, patch: Dict[str, Any], answer: str = "") -> List[str]:
        genesis = patch.get("genesis", {}) if isinstance(patch.get("genesis"), dict) else {}
        selected = genesis.get("selected_roles", [])
        if not isinstance(selected, list):
            selected = []
        custom = genesis.get("custom_roles", [])
        if not isinstance(custom, list):
            custom = []
        return self._normalize_roles([*selected, *custom])

    def _rebuild_state_from_answers(self, state: Dict[str, Any]) -> None:
        draft = blank_draft()
        selected_roles: List[str] = []
        for answer_item in state.get("answers", []) or []:
            if answer_item.get("skipped"):
                continue
            patch = json_patch_to_nested(answer_item.get("patch") or {})
            deep_merge(draft, patch)
            if answer_item.get("question_id") == "roles_choose":
                selected_roles = self._selected_roles_from_patch(
                    patch,
                    str(answer_item.get("answer") or ""),
                )
        state["draft"] = draft
        state["selected_roles"] = selected_roles

    def _normalize_roles(self, roles: List[Any]) -> List[str]:
        clean: List[str] = []
        for item in roles:
            role = normalize_role_name(str(item))
            if role and role not in clean:
                clean.append(role)
        return clean
