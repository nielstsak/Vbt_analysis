from typing import Dict, List, Any

class TabularReporter:
    
    def generate_stats_table(self, stats_payload: Dict[str, Dict[str, str]]) -> List[Dict[str, str]]:
        if not stats_payload:
            return []

        metrics_set = set()
        for series_data in stats_payload.values():
            metrics_set.update(series_data.keys())

        sorted_metrics = sorted(list(metrics_set))
        grid_rows: List[Dict[str, str]] = []

        for metric in sorted_metrics:
            row: Dict[str, str] = {"metric": metric}
            for series_name, series_data in stats_payload.items():
                row[series_name] = series_data.get(metric, "N/A")
            grid_rows.append(row)

        return grid_rows

    def generate_contingency_table(self, contingency_payload: Dict[str, int]) -> List[Dict[str, Any]]:
        if not contingency_payload:
            return []

        return [
            {
                "outcome": "True",
                "count": contingency_payload.get('contingencyCountTrue', 0)
            },
            {
                "outcome": "False",
                "count": contingency_payload.get('contingencyCountFalse', 0)
            }
        ]