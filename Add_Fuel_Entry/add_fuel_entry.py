import requests
import os
import json
import uuid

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

def connect_to_sm_rest(url, params, attempts=3):
    """
    Send request to Spritmonitor REST endpoint. A timeout or a server error is retried: the
    request carries a clientid, so a retry can never store the entry twice.
    """
    for attempt in range(1, attempts + 1):
        try:
            response = requests.request("GET", url, params=params, auth=bearer_auth, timeout=30)
        except requests.exceptions.RequestException:
            if attempt == attempts:
                raise
            continue
        if response.status_code >= 500 and attempt < attempts:
            continue
        if response.status_code != 200:
            raise Exception(
                "Request returned an error: {} {}".format(
                    response.status_code, response.text
                )
            )
        return check_for_errors(response.json())

def check_for_errors(result):
    """
    Spritmonitor answers with HTTP status 200 even when a request was rejected. Requests that add,
    update or delete an entry report the outcome in the response body instead: a rejected entry
    answers with "errors", the number of rejected fields, and "errormessages" describing them. A
    stored fuel up answers {"id": ...} without an "errors" field. Looking at the status code alone
    would mistake a rejected entry for a stored one, so always check the body as well.
    """
    if isinstance(result, dict) and result.get("errors"):
        raise Exception(
            "Request was rejected: {}".format(json.dumps(result.get("errormessages", {})))
        )
    return result

def add_fuel_entry(vehicle, tank, date, type, odometer, trip, quantity, quantityunit, fuelsort, price, currency, attributes, streets, percent, charge_power,
                   charge_duration, charge_info, stationname=None, location=None, country=None, note=None):
    """
    vehicle         Numeric Spritmonitor ID of vehicle to add a fuel up
    tank            Numeric ID of tank of vehicle to add a fuel up
    date            Date of fuel up in format DD.MM.YYYY
    type            Type of fuel up, must be one of: full, notfull, first, invalid
    odometer        Odometer value of fuel up
    trip            Driven distance since last fuel up
    quantity        Amount of fuel filled up
    quantityunit    Numeric ID of quantity unit, e.g. 1 for liter, 2 for US gallon, 5 for kWh, etc. For full list see general infos sample code
    fuelsort        Fuel sort of fuel up, e.g., 1 for diesel, 6 for gasoline, 19 for electricity, etc. For full list see general infos sample code
    price           Total cost of fuel up
    currency        Numeric ID of currency, e.g., 0 for EUR, 2 for USD, etc. For full list see general infos sample code
    attributes      Combination of one tire type (wintertires,summertires,allyeartires) and one driving style (slow,normal,fast) and one or more extras (ac,heating,trailer)
    streets         Combination of city, autobahn, land
    percent         Only for electric vehicles: Specifies the charge level in percent _after_ charging, only applicable for notfull charges
    charge_power    Only for electric vehicles: Specifies the power level in kW that was used to charge the vehicle
    charge_duration Only for electric vehicles: Specifies the duration in minutes that the vehicle was charged
    charge_info     Only for electric vehicles: Specifies the current type (ac,dc) as well as the source of measurement (source_wallbox,source_vehicle)
    stationname     Optional: Gas station company or charging provider
    location        Optional: Free text location of the station
    country         Optional: Numeric ID of the station's country, e.g. 1 for D, 2 for A, 3 for CH. Not the letter code:
                    a letter code is ignored and the entry is stored without a country. All ids are listed in the
                    API documentation (parameter "country" of adding a fueling)
    note            Optional: Free text note

    Returns the id of the stored fuel up.
    """

    if vehicle == 0:
        raise Exception("Invalid vehicle ID")

    url = f"{SM_API_URL}/vehicle/{vehicle}/tank/{tank}/fueling.json"
    params = {
        "date": date, "type": type, "odometer": odometer, "trip": trip, "quantity": quantity,
        "quantityunitid": quantityunit, "fuelsortid": fuelsort, "price": price, "currencyid": currency,
        "attributes": attributes, "streets": streets, "percent": percent, "charging_power": charge_power,
        "charging_duration": charge_duration, "charge_info": charge_info,
        "stationname": stationname, "location": location, "country": country, "note": note,
        # Generated once per entry and sent again on every retry: Spritmonitor stores an entry
        # with the same clientid only once. 32 hexadecimal digits, which uuid4().hex gives.
        "clientid": uuid.uuid4().hex,
    }
    # requests leaves out parameters that are None and encodes the rest (a note may contain & or #)
    result = connect_to_sm_rest(url, params)
    # A stored fuel up answers {"id": <id of the new entry>}
    print(json.dumps(result))
    return result["id"]

def main():
    vehicleId = 0 
    tankId = 1
    date = "30.03.2024"
    fuel_type = "notfull"
    odometer = 123456
    trip = 500
    quantity = 50
    quantityunit = 5
    fuelsort = 19
    price = 100
    currencyId = 0
    attributes = "summertires,normal,ac"
    streets = "land"
    percent = 80
    charge_power = 11.0
    charge_duration = 195
    charge_info = "ac,source_wallbox"
    fueling_id = add_fuel_entry(vehicleId, tankId, date, fuel_type, odometer, trip, quantity, quantityunit, fuelsort, price, currencyId, attributes,
                                streets, percent, charge_power, charge_duration, charge_info,
                                stationname="My wallbox", location="Home", country=1, note="Charged at home")
    print(f"Stored fuel up {fueling_id}")

if __name__ == "__main__":
    main()
