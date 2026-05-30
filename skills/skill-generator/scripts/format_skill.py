#!/usr/bin/env python3
"""
Skill Formatter — converts a Skill/KnowledgeSkill object into a well-formatted SKILL.md string.

Usage:
    python -m scripts.format_skill --case --id my_skill --name "My Skill" --category slow_sql ...
    python -m scripts.format_skill --from-json <skill_dict_json_file>

Can be used as a library:
    from scripts.format_skill import format_case_skill, format_knowledge_skill
"""
from __future__ import annotations

import json
import sys
import yaml
from pathlib import Path
from typing import Any


def _yaml_dump_frontmatter(meta: dict) -> str:
    """Dump a dict as YAML frontmatter with --- delimiters."""
    yaml_str = yaml.dump(meta, default_flow_style=False, allow_unicode=True, sort_keys=False)
    return f"---\n{yaml_str}---\n"


def _format_case_body(
    root_cause_summary: str = "",
    diagnosis_steps: list[dict] | None = None,
    root_causes: list[dict] | None = None,
    notes: list[str] | None = None,
) -> str:
    """Format the Markdown body for a Case Skill."""
    body_parts = []

    if root_cause_summary:
        body_parts.append(f"## 根因\n\n{root_cause_summary}\n")

    if diagnosis_steps:
        steps_text = "## 诊断步骤\n\n"
        for i, step in enumerate(diagnosis_steps, 1):
            step_num = step.get("step", i)
            action = step.get("action", "")
            tool = step.get("tool", "")
            condition = step.get("condition", "")
            sql_queries = step.get("sql_queries", [])
            phenomenon = step.get("phenomenon", "")
            phenomenon_analysis = step.get("phenomenon_analysis", "")

            step_block = f"### 步骤 {step_num}\n\n"
            step_block += f"**操作**：{action}\n"

            if tool:
                step_block += f"- 工具：`{tool}`\n"
            if condition:
                step_block += f"- 条件：{condition}\n"
            if sql_queries:
                step_block += "- 执行语句：\n\n"
                for sql in sql_queries:
                    step_block += f"```sql\n{sql}\n```\n\n"

            if phenomenon:
                step_block += f"\n**现象**：{phenomenon}\n\n"
            if phenomenon_analysis:
                step_block += f"**现象分析**：{phenomenon_analysis}\n"

            step_block += "\n---\n"
            steps_text += step_block

        body_parts.append(steps_text)

    if root_causes:
        recovery_text = "## 恢复手段\n\n"
        for i, rc in enumerate(root_causes, 1):
            rc_id = rc.get("id", f"root_cause_{i}")
            description = rc.get("description", "")
            recovery_desc = rc.get("recovery_description", description)
            commands = rc.get("recovery_commands", [])
            probability = rc.get("probability", "")

            prob_label = ""
            if probability:
                prob_label = f"（概率 {int(probability * 100)}%）"

            rc_block = f"### 根因{i}：{description}{prob_label}\n\n"
            rc_block += f"**描述**：{recovery_desc}\n\n"
            if commands:
                rc_block += "**具体命令**：\n\n"
                for cmd in commands:
                    rc_block += f"```sql\n{cmd}\n```\n\n"

            recovery_text += rc_block
        body_parts.append(recovery_text)

    if notes:
        notes_text = "## 注意事项\n\n"
        for note in notes:
            notes_text += f"- {note}\n"
        body_parts.append(notes_text)

    return "\n".join(body_parts)


def format_case_skill(skill_dict: dict) -> str:
    """Convert a case skill dict into a complete SKILL.md string."""
    meta = {
        "id": skill_dict.get("id", ""),
        "name": skill_dict.get("name", ""),
        "category": skill_dict.get("category", "slow_sql"),
        "version": skill_dict.get("version", "1.0"),
        "author": skill_dict.get("author", "运维团队"),
        "description": skill_dict.get("description", ""),
    }

    list_fields = ["symptoms", "keywords", "triggers", "evidence_required", "evidence_optional"]
    for field in list_fields:
        val = skill_dict.get(field, [])
        if val:
            meta[field] = val

    frontmatter = _yaml_dump_frontmatter(meta)

    body = _format_case_body(
        root_cause_summary=skill_dict.get("root_cause_summary", ""),
        diagnosis_steps=skill_dict.get("diagnosis_steps", []),
        root_causes=skill_dict.get("root_causes", []),
        notes=skill_dict.get("notes", []),
    )

    return frontmatter + "\n" + body


def format_knowledge_skill(skill_dict: dict) -> str:
    """Convert a knowledge skill dict into a complete SKILL.md string."""
    meta = {
        "id": skill_dict.get("id", ""),
        "name": skill_dict.get("name", ""),
        "category": skill_dict.get("category", "system_views"),
        "description": skill_dict.get("description", ""),
        "keywords": skill_dict.get("keywords", []),
    }

    if skill_dict.get("tags"):
        meta["tags"] = skill_dict["tags"]
    meta["version"] = skill_dict.get("version", "1.0")
    meta["author"] = skill_dict.get("author", "运维团队")

    frontmatter = _yaml_dump_frontmatter(meta)

    content = skill_dict.get("content", "")
    if content:
        body = content.strip()
    else:
        body = ""

    return frontmatter + "\n" + body


def save_skill(skill_text: str, output_dir: str, skill_id: str) -> str:
    """Save a SKILL.md file to the specified directory."""
    skill_dir = Path(output_dir) / skill_id
    skill_dir.mkdir(parents=True, exist_ok=True)
    skill_md = skill_dir / "SKILL.md"
    skill_md.write_text(skill_text, encoding="utf-8")
    return str(skill_md)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Format and save a db-clinic skill")
    parser.add_argument("--from-json", default=None,
                        help="Path to JSON file containing skill dict")
    parser.add_argument("--skill-type", choices=["case", "knowledge"], default="case",
                        help="Skill type to format")
    parser.add_argument("--output-dir", default=None,
                        help="Directory to save the skill (defaults to skills/extend_cases/)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print the formatted skill without saving")
    args = parser.parse_args()

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            skill_dict = json.load(f)
    else:
        print("Error: --from-json is required")
        sys.exit(1)

    skill_type = args.skill_type
    if "skill_type" in skill_dict:
        skill_type = skill_dict["skill_type"]

    if skill_type == "case":
        formatted = format_case_skill(skill_dict)
    else:
        formatted = format_knowledge_skill(skill_dict)

    if args.dry_run:
        print(formatted)
    else:
        base_dir = Path(__file__).parent.parent.parent
        output_dir = args.output_dir or str(base_dir / "skills" / "extend_cases")
        skill_id = skill_dict.get("id", "unknown_skill")
        saved_path = save_skill(formatted, output_dir, skill_id)
        print(f"✅ Skill saved to: {saved_path}")
        print("\n--- Content Preview ---\n")
        print(formatted[:2000])
        if len(formatted) > 2000:
            print(f"\n... (total {len(formatted)} chars, preview truncated)")


if __name__ == "__main__":
    main()