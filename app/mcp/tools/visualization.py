import html
import json


class VisualizationTool:
    name = "visualization"
    description = "Create a simple SVG bar chart"

    def execute(self, values: list[float] | dict[str, float], title: str = "Chart") -> dict:
        if isinstance(values, dict):
            items = list(values.items())
        elif isinstance(values, list) and all(
            isinstance(value, (int, float)) for value in values
        ):
            items = [(str(index + 1), value) for index, value in enumerate(values)]
        else:
            return {"success": False, "error": "Values must be a list or label/value dictionary"}

        if not items:
            return {"success": False, "error": "At least one value is required"}

        numeric_values = [float(value) for _, value in items]
        maximum = max(numeric_values) if numeric_values else 1
        minimum = min(numeric_values)
        if maximum == 0:
            maximum = 1

        width = max(420, len(items) * 80)
        chart_height = 240
        bars = []
        for index, (label, value) in enumerate(items):
            bar_height = max(1, chart_height * float(value) / maximum)
            x = 50 + index * 80
            y = chart_height - bar_height
            bars.append(
                f'<rect x="{x}" y="{y}" width="50" height="{bar_height}" fill="#4f46e5"/>'
                f'<text x="{x + 25}" y="{chart_height + 25}" text-anchor="middle">'
                f'{html.escape(str(label))}</text>'
            )

        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
            f'height="{chart_height + 50}" viewBox="0 0 {width} {chart_height + 50}">'
            f'<text x="{width // 2}" y="20" text-anchor="middle">'
            f'{html.escape(title)}</text>'
            f'{"".join(bars)}</svg>'
        )
        return {
            "success": True,
            "svg": svg,
            "data": json.dumps(dict(items)),
        }