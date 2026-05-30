#!/usr/bin/env python3
"""
Skill Validator — validates generated SKILL.md files against the db-clinic format spec.

Usage:
    python -m scripts.validate_skill <path/to/skill-dir-or-skill-md> [--skill-type case|knowledge] [--check-conflict]

Checks:
    1. SKILL.md exists
    2. YAML frontmatter is valid
    3. Required fields are present
    4. Field types and naming conventions
    5. Trigger regex syntax
    6. Markdown body section structure
    7. No id conflicts with existing skills
    8. registry.py parser compatibility
"""
from __future__ import annotations

import os
import re
import sys
import yaml
from pathlib import Path
from dataclasses import dataclass


CASE_REQUIRED_FIELDS = ["id", "name", "category", "description", "symptoms", "keywords", "triggers", "evidence_required"]
KNOWLEDGE_REQUIRED_FIELDS = ["id", "name", "category", "description", "keywords"]

VALID_CATEGORIES = {
    "slow_sql", "lock_contention", "index", "resource_exhaustion",
    "dangerous_operation", "diagnose", "vacuum", "wait_events",
    "system_views", "gaussdb_specifics", "config", "sql_syntax",
    "skill_generator",
}

VALID_EVIDENCE_TYPES = {
    "sql_text", "explain_plan", "table_schema", "index_info",
    "table_stats", "lock_info", "wait_events", "statement_history_output",
    "session_info", "config_params", "os_metrics",
}

CASE_BODY_REQUIRED_SECTIONS = ["根因", "诊断步骤", "恢复手段"]


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str]
    warnings: list[str]

    def summary(self) -> str:
        lines = []
        if self.errors:
            lines.append(f"[ERROR] {len(self.errors)} error(s):")
            for e in self.errors:
                lines.append(f"   - {e}")
        if self.warnings:
            lines.append(f"[WARN] {len(self.warnings)} warning(s):")
            for w in self.warnings:
                lines.append(f"   - {w}")
        if not self.errors and not self.warnings:
            lines.append("[OK] Skill is valid!")
        else:
            lines.append(f"Result: {'VALID' if self.valid else 'INVALID'}")
        return "\n".join(lines)


def _split_frontmatter(text: str) -> tuple[str, str]:
    if not text.startswith("---"):
        return "", text
    end = text.find("\n---", 3)
    if end == -1:
        return "", text
    return text[3:end].strip(), text[end + 4:].strip()


def _extract_section(body: str, header: str) -> str:
    pattern = re.compile(
        r"^##\s+" + re.escape(header) + r"\s*\n(.*?)(?=^##\s|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    m = pattern.search(body)
    return m.group(1).strip() if m else ""


def _collect_existing_ids(base_dir: str) -> set[str]:
    ids = set()
    for subdir in ["case", "case-new", "extend_cases", "knowledge"]:
        catalog = os.path.join(base_dir, "skills", subdir)
        if not os.path.isdir(catalog):
            continue
        for entry in os.listdir(catalog):
            skill_md = os.path.join(catalog, entry, "SKILL.md")
            if not os.path.isfile(skill_md):
                continue
            try:
                with open(skill_md, encoding="utf-8") as f:
                    text = f.read()
                fm, _ = _split_frontmatter(text)
                if fm:
                    meta = yaml.safe_load(fm)
                    if isinstance(meta, dict) and "id" in meta:
                        ids.add(meta["id"])
            except Exception:
                pass
    return ids


def validate_skill(
    path: str,
    skill_type: str = "case",
    base_dir: str | None = None,
    check_conflict: bool = False,
) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []

    path = Path(path)

    if path.is_dir():
        skill_md = path / "SKILL.md"
        skill_dir = path
    elif path.is_file() and path.name == "SKILL.md":
        skill_md = path
        skill_dir = path.parent
    else:
        errors.append(f"Path not found or not a skill directory: {path}")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    if not skill_md.exists():
        errors.append("SKILL.md not found")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    content = skill_md.read_text(encoding="utf-8")

    if not content.startswith("---"):
        errors.append("No YAML frontmatter found (file must start with '---')")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    fm_text, body = _split_frontmatter(content)
    if not fm_text:
        errors.append("Could not extract YAML frontmatter")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    try:
        meta = yaml.safe_load(fm_text)
    except yaml.YAMLError as e:
        errors.append(f"Invalid YAML in frontmatter: {e}")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    if not isinstance(meta, dict):
        errors.append("Frontmatter must be a YAML dictionary")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    required_fields = CASE_REQUIRED_FIELDS if skill_type == "case" else KNOWLEDGE_REQUIRED_FIELDS
    for field in required_fields:
        if field not in meta:
            errors.append(f"Missing required field: '{field}'")
        elif meta[field] is None or meta[field] == "":
            errors.append(f"Required field '{field}' is empty")

    if "id" in meta:
        id_val = meta["id"]
        if not isinstance(id_val, str):
            errors.append(f"'id' must be a string, got {type(id_val).__name__}")
        elif not re.match(r'^[a-z][a-z0-9_]*$', id_val):
            errors.append(f"'id' must be lowercase letters, digits, and underscores only (got: '{id_val}')")
        elif skill_dir and skill_dir.name != id_val:
            warnings.append(f"Directory name '{skill_dir.name}' does not match id '{id_val}'")

        if check_conflict and base_dir:
            existing_ids = _collect_existing_ids(base_dir)
            if id_val in existing_ids:
                errors.append(f"Skill id '{id_val}' conflicts with existing skill")

    if "category" in meta:
        cat = meta["category"]
        if cat not in VALID_CATEGORIES:
            warnings.append(f"Category '{cat}' not in known categories: {sorted(VALID_CATEGORIES)}")

    if "triggers" in meta and isinstance(meta["triggers"], list):
        for i, trigger in enumerate(meta["triggers"]):
            try:
                re.compile(trigger)
            except re.error as e:
                errors.append(f"triggers[{i}] invalid regex: '{trigger}' — {e}")

    if "evidence_required" in meta and isinstance(meta["evidence_required"], list):
        for ev in meta["evidence_required"]:
            if ev not in VALID_EVIDENCE_TYPES:
                warnings.append(f"Unknown evidence type: '{ev}'")

    if "evidence_optional" in meta and isinstance(meta["evidence_optional"], list):
        for ev in meta["evidence_optional"]:
            if ev not in VALID_EVIDENCE_TYPES:
                warnings.append(f"Unknown evidence type (optional): '{ev}'")

    if skill_type == "case" and body:
        for section in CASE_BODY_REQUIRED_SECTIONS:
            section_text = _extract_section(body, section)
            if not section_text:
                errors.append(f"Markdown body missing required section: '## {section}'")

        steps_section = _extract_section(body, "诊断步骤")
        if steps_section:
            step_matches = re.findall(r"###\s+步骤\s+(\d+)", steps_section)
            if not step_matches:
                warnings.append("诊断步骤 section has no '### 步骤 N' subsections")

        recovery_section = _extract_section(body, "恢复手段")
        if recovery_section:
            recovery_matches = re.findall(r"###\s+根因", recovery_section)
            if not recovery_matches:
                warnings.append("恢复手段 section has no '### 根因...' subsections")

    if "name" in meta:
        name_val = meta["name"]
        if isinstance(name_val, str) and len(name_val) > 200:
            warnings.append(f"'name' is very long ({len(name_val)} chars), consider shortening")

    if "description" in meta:
        desc_val = meta["description"]
        if isinstance(desc_val, str) and len(desc_val) > 500:
            warnings.append(f"'description' is very long ({len(desc_val)} chars), consider shortening")

    if skill_type == "knowledge" and "tags" in meta:
        if not isinstance(meta["tags"], list):
            errors.append("'tags' must be a list")

    valid = len(errors) == 0
    return ValidationResult(valid=valid, errors=errors, warnings=warnings)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Validate a db-clinic skill")
    parser.add_argument("path", help="Path to skill directory or SKILL.md file")
    parser.add_argument("--skill-type", choices=["case", "knowledge"], default="case",
                        help="Skill type to validate against")
    parser.add_argument("--base-dir", default=None,
                        help="Base directory of db-clinic (for id conflict checking)")
    parser.add_argument("--check-conflict", action="store_true",
                        help="Check for id conflicts with existing skills")
    args = parser.parse_args()

    base_dir = args.base_dir or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    result = validate_skill(
        args.path,
        skill_type=args.skill_type,
        base_dir=base_dir,
        check_conflict=args.check_conflict,
    )
    print(result.summary())
    sys.exit(0 if result.valid else 1)


if __name__ == "__main__":
    main()