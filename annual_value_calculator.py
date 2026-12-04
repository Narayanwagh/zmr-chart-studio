"""
annual_value_calculator.py
Module for calculating intermediate annual market values using compound interpolation
and calculating implied CAGR & discrepancies.
"""

from typing import Dict, List, Tuple, Any


class AnnualValueCalculator:
    def __init__(self, discrepancy_threshold: float = 0.5):
        self.discrepancy_threshold = discrepancy_threshold

    def compute_timeline(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Takes parsed market data and ensures a complete list of (year, value) points
        from base_year to forecast_year.
        Returns updated data dictionary with:
        - 'years': List[int]
        - 'values': List[float]
        - 'implied_cagr': float
        - 'cagr_discrepancy': float
        - 'has_material_discrepancy': bool
        - 'footnote': str
        """
        base_year = parsed_data.get("base_year")
        forecast_year = parsed_data.get("forecast_year")
        base_val = parsed_data.get("base_value")
        forecast_val = parsed_data.get("forecast_value")
        reported_cagr = parsed_data.get("cagr")

        if not (base_year and forecast_year and base_val and forecast_val):
            return parsed_data

        years = list(range(base_year, forecast_year + 1))
        num_years = forecast_year - base_year

        # 1. Compute Implied CAGR from endpoints
        if num_years > 0 and base_val > 0:
            implied_cagr = ((forecast_val / base_val) ** (1.0 / num_years) - 1.0) * 100.0
        else:
            implied_cagr = 0.0

        parsed_data["implied_cagr"] = round(implied_cagr, 2)

        if reported_cagr is not None:
            cagr_diff = abs(implied_cagr - reported_cagr)
            parsed_data["cagr_discrepancy"] = round(cagr_diff, 2)
            parsed_data["has_material_discrepancy"] = cagr_diff > self.discrepancy_threshold
        else:
            parsed_data["cagr_discrepancy"] = 0.0
            parsed_data["has_material_discrepancy"] = False

        # 2. Check if actual annual values were reported
        existing_annuals = parsed_data.get("annual_values", {})
        values = []

        if parsed_data.get("intermediate_source") == "Reported" and len(existing_annuals) == len(years):
            for y in years:
                values.append(existing_annuals[y])
            parsed_data["footnote"] = ""
        else:
            # Compound interpolation formula:
            # Intermediate Value = Base Value * (Forecast Value / Base Value) ** ((Year - Base Year) / (Forecast Year - Base Year))
            ratio = forecast_val / base_val
            for y in years:
                if y == base_year:
                    val = base_val
                elif y == forecast_year:
                    val = forecast_val
                else:
                    exponent = (y - base_year) / float(num_years)
                    val = base_val * (ratio ** exponent)
                values.append(round(val, 2))

            parsed_data["intermediate_source"] = "Estimated"
            parsed_data["footnote"] = "Intermediate annual values estimated from reported endpoints."

        parsed_data["years"] = years
        parsed_data["values"] = values

        return parsed_data
