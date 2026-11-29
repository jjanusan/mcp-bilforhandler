"""
MCP-server for en bilforhandler.

Leser Automobile.csv og tilbyr noen verktøy (tools) som en språkmodell kan
kalle via Model Context Protocol (MCP). Serveren nås på http://localhost:8000/mcp.
"""

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

# ---------------------------------------------------------------------------
# 1. Les og klargjør dataene (kjøres én gang når serveren starter)
# ---------------------------------------------------------------------------

df = pd.read_csv("data/Automobile.csv")

df["id"] = df.index                           # fast nummer per bil
df["name"] = df["name"].str.title()           # "ford pinto" -> "Ford Pinto"
df["model_year"] = df["model_year"] + 1900    # 70 -> 1970

# Norske enheter. Høy mpg betyr lavt forbruk: l/100 km = 235.215 / mpg
df["liter_per_100km"] = 235.215 / df["mpg"]
df["weight_kg"] = df["weight"] * 0.4536

# Regresjon: hva er forventet forbruk for en bil med gitt vekt, hestekrefter
# og årsmodell? Modellvalget er begrunnet i eda/eda.ipynb.
# Biler uten kjent horsepower er ikke med i modellen og får NaN.
model = smf.ols(
    "np.log(liter_per_100km) ~ np.log(weight_kg) + np.log(horsepower) + C(model_year)",
    data=df,
).fit()
df["expected_liter_per_100km"] = np.exp(model.predict(df))

# -20 betyr at bilen bruker 20 % mindre drivstoff enn forventet
df["fuel_vs_expected_percent"] = (df["liter_per_100km"] / df["expected_liter_per_100km"] - 1) * 100

df = df.round(1)

# Kolonnene som sendes tilbake til klienten
SHOW = [
    "id", "name", "model_year", "origin", "mpg", "liter_per_100km",
    "horsepower", "acceleration", "weight_kg", "fuel_vs_expected_percent",
]


def as_list(table):
    """Gjør en tabell om til en liste med én dict per bil. NaN blir None, som JSON forstår."""
    return table[SHOW].astype(object).where(table[SHOW].notna(), None).to_dict("records")


# ---------------------------------------------------------------------------
# 2. Verktøyene. Teksten i """...""" er det språkmodellen leser for å velge verktøy.
# ---------------------------------------------------------------------------

mcp = MCPServer(
    name="bilforhandler",
    instructions=(
        "Tools for a car dealer. mpg = miles per gallon (higher is better). "
        "liter_per_100km is the same in metric units (lower is better). "
        "acceleration = seconds from 0 to 60 mph (lower is faster). "
        "fuel_vs_expected_percent compares fuel use with what is expected for a car of the "
        "same weight, horsepower and model year (negative is better)."
    ),
)


@mcp.tool()
def most_fuel_efficient(x: int = 5) -> list[dict]:
    """Return the x cars that use the least fuel (highest mpg). x is between 1 and 50."""
    x = max(1, min(x, 50))
    return as_list(df.sort_values("mpg", ascending=False).head(x))


@mcp.tool()
def most_horsepower(x: int = 5) -> list[dict]:
    """Return the x cars with the most horsepower. x is between 1 and 50."""
    x = max(1, min(x, 50))
    return as_list(df.sort_values("horsepower", ascending=False).head(x))


@mcp.tool()
def origin_statistics() -> list[dict]:
    """Statistics per country/region of origin: number of cars, share of all cars,
    and average fuel use, horsepower and weight."""
    stats = df.groupby("origin").agg(
        n_cars=("id", "count"),
        avg_liter_per_100km=("liter_per_100km", "mean"),
        avg_horsepower=("horsepower", "mean"),
        avg_weight_kg=("weight_kg", "mean"),
    )
    stats["share_percent"] = stats["n_cars"] / len(df) * 100
    return stats.round(1).reset_index().to_dict("records")


@mcp.tool()
def better_than_expected(x: int = 5) -> list[dict]:
    """Return the x cars that use the least fuel compared with what is expected for a car of the
    same weight, horsepower and model year. fuel_vs_expected_percent = -20 means the car uses
    20 percent less fuel than expected. x is between 1 and 50."""
    x = max(1, min(x, 50))
    return as_list(df.sort_values("fuel_vs_expected_percent").head(x))


@mcp.tool()
def search_cars(name: str) -> list[dict]:
    """Search for cars by (part of) the name, e.g. 'toyota'. Returns at most 20 cars with their ids."""
    hits = df[df["name"].str.contains(name, case=False, regex=False)]
    return as_list(hits.head(20))


@mcp.tool()
def car_highlights(car_id: int) -> dict:
    """Selling points for one car (use the id from search_cars). Lists the properties where
    the car is among the best 25 percent of all cars. Only real strengths are listed."""
    if car_id not in df["id"].values:
        # ToolError sendes tilbake til modellen som en lesbar feilmelding
        raise ToolError(f"No car with id {car_id}. Use search_cars to find valid ids.")
    car = df.loc[car_id]

    # En sammenligning med NaN blir False, så biler uten horsepower får ingen styrke der
    strengths = []
    if car["mpg"] >= df["mpg"].quantile(0.75):
        strengths.append("Fuel efficiency: among the 25 percent most efficient cars")
    if car["horsepower"] >= df["horsepower"].quantile(0.75):
        strengths.append("Power: among the 25 percent most powerful cars")
    if car["acceleration"] <= df["acceleration"].quantile(0.25):
        strengths.append("Acceleration: among the 25 percent fastest cars")
    if car["fuel_vs_expected_percent"] <= -10:
        strengths.append(
            f"Uses {abs(car['fuel_vs_expected_percent']):.0f} percent less fuel than expected "
            "for its weight, horsepower and model year"
        )

    return {"car": as_list(df.loc[[car_id]])[0], "strengths": strengths}


# ---------------------------------------------------------------------------
# 3. Start serveren
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print(f"Leste {len(df)} biler. Starter MCP-server på port 8000.")
    # 0.0.0.0 = lytt på alle nettverkskort. Nødvendig i Docker, ellers når
    # ingen utenfor containeren serveren.
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000)
