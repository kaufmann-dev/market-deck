"""Financial statements built from Yahoo's fundamentals timeseries."""

# (key, label, Yahoo types). The first type with data for a period wins: Yahoo returns
# empty blocks for TotalRevenue and EBITDA but still serves their near equivalents.
STATEMENTS = {
    "income": [
        ("revenue", "Revenue", ("TotalRevenue", "OperatingRevenue")),
        ("costOfRevenue", "Cost of revenue", ("CostOfRevenue",)),
        ("grossProfit", "Gross profit", ("GrossProfit",)),
        ("operatingIncome", "Operating income", ("OperatingIncome",)),
        ("ebitda", "EBITDA", ("EBITDA", "NormalizedEBITDA")),
        ("netIncome", "Net income", ("NetIncome",)),
    ],
    "balance": [
        ("cash", "Cash and equivalents", ("CashAndCashEquivalents",)),
        ("currentAssets", "Current assets", ("CurrentAssets",)),
        ("totalAssets", "Total assets", ("TotalAssets",)),
        ("currentLiabilities", "Current liabilities", ("CurrentLiabilities",)),
        ("totalLiabilities", "Total liabilities", ("TotalLiabilitiesNetMinorityInterest",)),
        ("totalDebt", "Total debt", ("TotalDebt",)),
        ("equity", "Shareholders' equity", ("StockholdersEquity",)),
    ],
    "cashflow": [
        ("operatingCashFlow", "Operating cash flow", ("OperatingCashFlow",)),
        ("capitalExpenditure", "Capital expenditure", ("CapitalExpenditure",)),
        ("freeCashFlow", "Free cash flow", ("FreeCashFlow",)),
        ("investingCashFlow", "Investing cash flow", ("InvestingCashFlow",)),
        ("financingCashFlow", "Financing cash flow", ("FinancingCashFlow",)),
        ("endCash", "Cash at end of period", ("EndCashPosition",)),
    ],
}
PERIOD_TYPES = ("annual", "quarterly")

YAHOO_TYPES = [
    f"{period}{yahoo_type}"
    for period in PERIOD_TYPES
    for lines in STATEMENTS.values()
    for _key, _label, yahoo_types in lines
    for yahoo_type in yahoo_types
]


def build_statements(timeseries: dict[str, list[dict]]) -> dict | None:
    """Statements per period type: shared period dates, oldest first, and one row per
    line item with a value (or None) for each date. None if Yahoo has no statements."""
    currency = None
    result = {}
    for period in PERIOD_TYPES:
        by_line: dict[str, dict[str, float]] = {}
        for lines in STATEMENTS.values():
            for key, _label, yahoo_types in lines:
                values: dict[str, float] = {}
                for yahoo_type in yahoo_types:
                    for point in timeseries.get(f"{period}{yahoo_type}") or []:
                        if point["value"] is not None:
                            values.setdefault(point["date"], point["value"])
                            currency = currency or point["currency"]
                by_line[key] = values

        dates = sorted({day for values in by_line.values() for day in values})
        result[period] = {
            "dates": dates,
            **{
                statement: [
                    {
                        "key": key,
                        "label": label,
                        "values": [by_line[key].get(day) for day in dates],
                    }
                    for key, label, _types in lines
                    if by_line[key]
                ]
                for statement, lines in STATEMENTS.items()
            },
        }

    if not any(result[period]["dates"] for period in PERIOD_TYPES):
        return None
    return {"currency": currency, **result}
