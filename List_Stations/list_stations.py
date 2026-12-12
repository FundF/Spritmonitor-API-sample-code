import requests
import os
import json

SM_API_URL = "https://api.spritmonitor.de/v1"

# To set your enviornment variables in your terminal run the following line:
# export 'BEARER_TOKEN'='<your_bearer_token>'
# export 'APP_TOKEN'='<your_app_token>'
bearer_token = os.environ.get("BEARER_TOKEN")
app_token = os.environ.get("APP_TOKEN")

def bearer_auth(r):
    """
    Set authorization header
    """

    r.headers["Authorization"] = f"Bearer {bearer_token}"
    r.headers["Application-ID"] = app_token
    r.headers["User-Agent"] = "Python Spritmonitor API Access Example"
    return r

def connect_to_sm_rest(url):
    """
    Send request to Spritmonitor REST endpoint
    """
    response = requests.request("GET", url, auth=bearer_auth, timeout=30)
    if response.status_code != 200:
        raise Exception(
            "Request returned an error: {} {}".format(
                response.status_code, response.text
            )
        )
    return response.json()

def list_stations():
    """
    The gas stations and charging points of the user, built from all their fuel ups: pinned
    stations first, then by use, at most 20 of each kind. The list follows the fuel ups by itself.

    Each station carries the numeric "countryid" that adding a fuel up expects as "country" (the
    fuel up list only returns the letter code), so a station from this list can be passed on as is:
    stationname, location, countryid and position.
    """
    return connect_to_sm_rest(f"{SM_API_URL}/stations.json")

def main():
    stations = list_stations()
    print(json.dumps(stations, indent=4, ensure_ascii=False))

    for station in stations:
        kind = "charging point" if station["uses_charge"] > station["uses_fuel"] else "gas station"
        print(f"{station['stationname'] or '-'} ({kind}), {station['location'] or '-'}, "
              f"country {station['country'] or '-'} = id {station['countryid']}, "
              f"last used {station['lastdate']}{', pinned' if station['pinned'] else ''}")

if __name__ == "__main__":
    main()
