from __future__ import annotations


class BasicTextPostprocessor:
    name = "basic-text"

    def process(self, segments: list[dict[str, object]]) -> list[dict[str, object]]:
        processed: list[dict[str, object]] = []
        for segment in segments:
            updated = dict(segment)
            text = " ".join(str(updated.get("text", "")).split())
            updated["text"] = text
            processed.append(updated)
        return processed
