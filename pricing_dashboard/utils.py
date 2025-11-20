from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


@dataclass
class CountryRisk:
    name: str
    sovereign_rating: str  # e.g., 'AAA', 'BBB-', 'CCC+'
    political_stability_index: float  # -2.5 to 2.5 (World Bank WGI scale)
    expropriation_score: float  # 0-10 higher is riskier
    currency_convertibility_score: float  # 0-10 higher is riskier
    contract_frustration_score: float  # 0-10 higher is riskier


RATING_TO_PD_BASIS_POINTS: Dict[str, float] = {
    # Illustrative long-term sovereign rating to annual default probability (bps)
    "AAA": 5.0,
    "AA+": 7.0,
    "AA": 9.0,
    "AA-": 12.0,
    "A+": 16.0,
    "A": 20.0,
    "A-": 30.0,
    "BBB+": 45.0,
    "BBB": 65.0,
    "BBB-": 100.0,
    "BB+": 150.0,
    "BB": 220.0,
    "BB-": 320.0,
    "B+": 480.0,
    "B": 700.0,
    "B-": 1000.0,
    "CCC+": 1500.0,
    "CCC": 2000.0,
    "CCC-": 3000.0,
}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def map_rating_to_pd(rating: str) -> float:
    """Return annual probability of default as a decimal from a credit rating.

    Example: 100 bps -> 0.01
    """
    rating = rating.strip().upper()
    bps = RATING_TO_PD_BASIS_POINTS.get(rating, 200.0)  # fallback if unknown
    return bps / 10_000.0


def compute_base_political_risk(country: CountryRisk) -> float:
    """Compute a composite political risk factor 0.5x to 2.0x.

    Combines WGI-like stability and peril scores. Higher means riskier.
    """
    # Normalize stability (-2.5..2.5) -> (0..1), where 1 is most risky
    stability_norm = (2.5 - clamp(country.political_stability_index, -2.5, 2.5)) / 5.0

    # Scores are 0..10 where higher is riskier -> 0..1 scale
    exprop = clamp(country.expropriation_score, 0.0, 10.0) / 10.0
    convert = clamp(country.currency_convertibility_score, 0.0, 10.0) / 10.0
    contract = clamp(country.contract_frustration_score, 0.0, 10.0) / 10.0

    composite = 0.35 * stability_norm + 0.25 * exprop + 0.2 * convert + 0.2 * contract
    # Map composite (0..1) -> factor (0.5..2.0)
    return 0.5 + 1.5 * composite


def simulate_loss_distribution(
    exposure: float,
    attachment: float,
    limit: float,
    frequency_lambda: float,
    severity_mu: float,
    severity_sigma: float,
    trials: int = 25_000,
) -> Tuple[np.ndarray, float]:
    """Simple compound Poisson-lognormal loss model; returns simulated annual losses and mean.
    """
    frequency = np.random.poisson(lam=max(1e-6, frequency_lambda), size=trials)
    severities = np.exp(np.random.normal(loc=severity_mu, scale=severity_sigma, size=trials))
    gross_losses = frequency * severities * exposure

    # Apply layer terms
    covered = np.clip(gross_losses - attachment, 0.0, limit)
    return covered, float(np.mean(covered))


def expected_loss_price(
    country: CountryRisk,
    tenor_years: int,
    exposure: float,
    attachment: float,
    limit: float,
    peril_weights: Dict[str, float],
    expense_load: float = 0.10,
    profit_load: float = 0.10,
    corr_mult: float = 1.15,
) -> Dict[str, float]:
    """Compute a technical premium with simple peril blending and loads.

    peril_weights keys: 'expropriation', 'currency', 'contract'
    """
    base_pd = map_rating_to_pd(country.sovereign_rating)
    pol_factor = compute_base_political_risk(country)

    # Blend peril intensities around base_pd and political factor
    w_ex = peril_weights.get("expropriation", 0.34)
    w_cc = peril_weights.get("currency", 0.33)
    w_cf = peril_weights.get("contract", 0.33)

    # Frequency approximations per year
    lambda_ex = base_pd * 1.8 * pol_factor * w_ex
    lambda_cc = base_pd * 1.4 * pol_factor * w_cc
    lambda_cf = base_pd * 1.2 * pol_factor * w_cf
    frequency_lambda = corr_mult * (lambda_ex + lambda_cc + lambda_cf)

    # Severity proxy via lognormal parameters (illustrative)
    severity_mu = np.log(0.02)  # 2% of exposure per event on average
    severity_sigma = 1.0

    losses, mean_loss = simulate_loss_distribution(
        exposure=exposure,
        attachment=attachment,
        limit=limit,
        frequency_lambda=frequency_lambda,
        severity_mu=severity_mu,
        severity_sigma=severity_sigma,
    )

    annual_expected = mean_loss
    total_expected = annual_expected * max(1, tenor_years)

    technical_premium = total_expected
    premium_with_expense = technical_premium * (1.0 + expense_load)
    quoted_premium = premium_with_expense * (1.0 + profit_load)

    return {
        "base_pd": base_pd,
        "political_factor": pol_factor,
        "frequency_lambda": frequency_lambda,
        "annual_expected_loss": annual_expected,
        "total_expected_loss": total_expected,
        "technical_premium": technical_premium,
        "quoted_premium": quoted_premium,
        "losses_sample": losses,
    }


def validate_inputs(
    exposure: float,
    attachment: float,
    limit: float,
    tenor_years: int,
) -> List[str]:
    errors: List[str] = []
    if exposure <= 0:
        errors.append("Exposure must be > 0")
    if attachment < 0:
        errors.append("Attachment must be >= 0")
    if limit <= 0:
        errors.append("Limit must be > 0")
    if attachment >= attachment + limit:
        errors.append("Attachment must be less than attachment + limit")
    if tenor_years <= 0:
        errors.append("Tenor must be >= 1 year")
    return errors

