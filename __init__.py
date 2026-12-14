"""QPR's latest or live league score and next fixture (football-data.org)."""
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from src.plugins.base import PluginBase, PluginResult

URL = "https://api.football-data.org/v4/competitions/ELC/matches"
UK = ZoneInfo("Europe/London")


def name(team):
    if "Queens Park" in team["name"]:
        return "QPR"
    return (team.get("shortName") or team["name"]).upper()


class QprScoresPlugin(PluginBase):
    @property
    def plugin_id(self):
        return "qpr_scores"

    def fetch_data(self) -> PluginResult:
        key = self.config.get("api_key")
        if not key:
            return PluginResult(available=False, error="API key missing")
        try:
            r = requests.get(URL, headers={"X-Auth-Token": key}, timeout=10)
            r.raise_for_status()
            games = sorted(
                (m for m in r.json()["matches"]
                 if "QPR" in (name(m["homeTeam"]), name(m["awayTeam"]))),
                key=lambda m: m["utcDate"])
        except (requests.RequestException, ValueError, KeyError) as e:
            return PluginResult(available=False, error=str(e))

        live = [m for m in games if m["status"] in ("IN_PLAY", "PAUSED")]
        done = [m for m in games if m["status"] == "FINISHED"]
        ahead = [m for m in games if m["status"] in ("SCHEDULED", "TIMED")]

        lines = ["NO QPR MATCH", "", ""]
        match = (live or done[-1:] or [None])[-1]
        if match:
            score = match["score"]["fullTime"]
            for i, side in enumerate(("home", "away")):
                goals = score[side] if score[side] is not None else 0
                lines[i] = f"{name(match[side + 'Team'])[:12]:<12} {goals:>2}"
            lines[2] = "LIVE" if live else "FULL TIME"
        next_game = ""
        if ahead:
            m = ahead[0]
            home = name(m["homeTeam"]) == "QPR"
            other = name(m["awayTeam" if home else "homeTeam"])
            when = datetime.fromisoformat(
                m["utcDate"].replace("Z", "+00:00")).astimezone(UK)
            next_game = f"{when:%d/%m} {'H' if home else 'A'} {other}"[:15]
        data = {"line_1": lines[0], "line_2": lines[1], "line_3": lines[2],
                "next_game": next_game}
        return PluginResult(available=True, data=data, formatted_lines=lines)
