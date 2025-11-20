from __future__ import annotations

from typing import Dict

import numpy as np

from .utils import (
    CountryRisk,
    compute_base_political_risk,
    expected_loss_price,
    map_rating_to_pd,
)


def price_policy(
    country_name: str,
    sovereign_rating: str,
    political_stability_index: float,
    expropriation_score: float,
    currency_convertibility_score: float,
    contract_frustration_score: float,
    exposure: float,
    attachment: float,
    limit: float,
    tenor_years: int,
    peril_weights: Dict[str, float],
    expense_load: float = 0.10,
    profit_load: float = 0.10,
    corr_mult: float = 1.15,
) -> Dict[str, float]:
    country = CountryRisk(
        name=country_name,
        sovereign_rating=sovereign_rating,
        political_stability_index=political_stability_index,
        expropriation_score=expropriation_score,
        currency_convertibility_score=currency_convertibility_score,
        contract_frustration_score=contract_frustration_score,
    )

    result = expected_loss_price(
        country=country,
        tenor_years=tenor_years,
        exposure=exposure,
        attachment=attachment,
        limit=limit,
        peril_weights=peril_weights,
        expense_load=expense_load,
        profit_load=profit_load,
        corr_mult=corr_mult,
    )

    return result

