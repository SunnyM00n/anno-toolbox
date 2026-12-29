"""The trade route system of goods in 2205's reference sheet: the traders, the route vehicles and the limits of a route.
Nothing here was run in the game (docs/reference/asset-patterns.md, "Anno 2205")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "trade-routes",
        "trade",
        "Trade routes of goods: the traders of the world market, the route vehicles and their items, the route feedback of "
        "a session, the duration and the limits of a route",
        features=(
            SSelector("Trader"),
            SSelector("TraderouteVehicle"),
            SSelector("TradeFeedbackVehicle"),
            SSelector("WorldMarketFeature"),
            SSelector("SessionEarth", "Trader"),
        ),
        ui_features=(
            SSelector("WorldMarketFrame"),
            SSelector("InfoTip", "Route|Trade"),
            SSelector("MenuFrame", "Route"),
        ),
        tags=(
            "TradeRouteFeedback",
            "VehicleTypesPortToDC",
            "VehicleTypesPortToPort",
            "ExtraVehicleCountPerDC",
            "Tradingpool",
            "OfferWeight",
            "RequestWeight",
            "TraderAvailability",
            "TargetTrader",
            "RouteDurationTime",
            "RouteExpirationWarningTime",
            "RouteExpirationOfferTime",
            "TransportBaseCost",
            "AllowedTradeRouteDestinations",
            "ImportTooltip",
            "ExportTooltip",
            "=HasWorldMarketRoute",
            "=CorporationHasTradeRouteUpkeep",
            "=CorporationHasTradeRouteCosts",
            "=TradeRouteAnyWarning",
            "=IsWorldMarketRouteDurationIncreased",
            "=IsTradeRouteEffectedBySolarFlare",
            "=ChangeWorldMarketRouteLimit",
            "=IncreaseWorldMarketRouteDuration",
            "=TraderouteVehicle",
            "=RouteLimit",
        ),
        movies=(r"Routes|WorldMarket|WorldMarketNews|ObjectmenuTrader",),
        kinds=("item-trade-route-vehicle", "unit-support", "goods-goods", "session-earth"),
        facts=(
            "No asset is a route: a route is the player's own data (its legs and amounts) and the engine's trade route"
            " manager; the assets give what it reads: the vehicles, the traders, the limits, the texts.",
            "A trader (Trader, 6: the Earth trader and the others) holds a trading pool (Tradingpool: a good or a"
            " ConvertibleGood, an offer weight, a request weight and an availability: OfferOnly on 13 entries,"
            " RequestOnly on 3): what the world market offers and asks for.",
            "A route's vehicles are crafted items (TraderouteVehicle, 18: a crafting time, an upkeep in credits); the"
            " session says which vehicle types serve port to distribution center and port to port (TradeRouteFeedback,"
            " 23 sessions) and how many extra vehicles a distribution center adds (ExtraVehicleCountPerDC).",
            "The vehicles the player sees are feedback vehicles (TradeFeedbackVehicle, 8); the engine's route layers are"
            " Water and Air, and the markers and piers of a route are scenery of the session. Researches unlock route"
            " vehicles (10 effects) and raise the income for traded goods or cut the trade expense (5 each).",
            "A world market route has a duration (2 hours), a first warning (15 minutes before it ends) and an offer to renew"
            " (2 minutes before), all in WorldMarketFeature; research effects may change the duration and the limit"
            " (named in the engine's lists; no asset of this build uses them).",
            "A region's TransportBaseCost prices a transport; the route limit and the upkeep are the corporation's"
            " (CorporationHasTradeRouteUpkeep and ...Costs in tips; the difficulty's TradeRouteAdminCosts).",
            "The panel is the world market frame (tooltips of price, trend, import, export, routes and the region filter)"
            " and the routes menu; the events a route raises are TradeRouteCreated, Changed, Deleted, the two expiry"
            " warnings and Expired, and the notifications of a route created to sell or to buy.",
            "Energy uses the same routes with an allowance of its own (energy-transfer).",
        ),
    ),
)
