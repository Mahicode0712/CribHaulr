"""Generate TypeScript schema interfaces directly from FastAPI's OpenAPI spec."""
from pathlib import Path
from typing import Any

from backend.main import app


def _ts_type(schema: dict[str, Any], schemas: dict[str, Any]) -> str:
    if "$ref" in schema:
        return schema["$ref"].split("/")[-1]
    if "anyOf" in schema:
        parts = [_ts_type(sub, schemas) for sub in schema["anyOf"]]
        return " | ".join(dict.fromkeys(parts))
    if "allOf" in schema:
        parts = [_ts_type(sub, schemas) for sub in schema["allOf"]]
        return " & ".join(parts)
    if "enum" in schema:
        return " | ".join(repr(v).replace("'", '"') for v in schema["enum"])
    t = schema.get("type")
    if t == "null":
        return "null"
    if t in {"integer", "number"}:
        return "number"
    if t == "boolean":
        return "boolean"
    if t == "string":
        return "string"
    if t == "array":
        items = schema.get("items", {})
        return f"Array<{_ts_type(items, schemas)}>"
    if t == "object":
        addl = schema.get("additionalProperties")
        if isinstance(addl, dict):
            return f"Record<string, {_ts_type(addl, schemas)}>"
        return "Record<string, unknown>"
    return "unknown"


def generate() -> str:
    spec = app.openapi()
    schemas: dict[str, Any] = spec.get("components", {}).get("schemas", {})
    lines = [
        "// Auto-generated from FastAPI OpenAPI schema via scripts/generate_openapi_types.py",
        "",
    ]
    for name in sorted(schemas):
        schema = schemas[name]
        props: dict[str, Any] = schema.get("properties", {})
        required = set(schema.get("required", []))
        lines.append(f"export interface {name} {{")
        for prop_name, prop_schema in props.items():
            opt = "" if prop_name in required else "?"
            ts = _ts_type(prop_schema, schemas)
            lines.append(f"  {prop_name}{opt}: {ts};")
        lines.append("}")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    out_path = Path(__file__).resolve().parent.parent / "src" / "types" / "api.generated.ts"
    out_path.write_text(generate(), encoding="utf-8")
    print(f"Wrote {out_path}")
