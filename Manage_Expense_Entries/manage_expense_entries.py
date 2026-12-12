import requests
import os
import json
import uuid
import datetime
from urllib.parse import quote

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
    response = requests.request("GET", url, auth=bearer_auth)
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
    update or delete an entry report the outcome in the response body instead: a rejected request
    answers with "errors", the number of problems, and "errormessages" describing them. An update
    or delete that went through answers "errors": 0, a stored expense {"id": ...} without an
    "errors" field. Looking at the status code alone would mistake a rejected entry for a stored
    one, so always check the body as well.
    """
    if isinstance(result, dict) and result.get("errors"):
        raise Exception(
            "Request was rejected: {}".format(json.dumps(result.get("errormessages", {})))
        )
    return result

def add_expense_entry(vehicle, date, costtype, price, currency, odometer, note, repeatinterval=0):
    """
    vehicle         Numeric Spritmonitor ID of the vehicle to add the expense to
    date            Date of the expense in format DD.MM.YYYY
    costtype        Numeric ID of the cost type, e.g. 7 for insurance. For the full list see the
                    general infos sample code
    price           Amount of money that was payed
    currency        Numeric ID of the currency, e.g. 0 for EUR, 2 for USD. For the full list see
                    the general infos sample code
    odometer        Odometer value at the time of the expense
    note            Free text note for the expense
    repeatinterval  Repeat interval in months for a recurring expense, 0 for a one-off expense

    Returns the id of the stored expense, which updating and deleting it need.
    """

    if vehicle == 0:
        raise Exception("Invalid vehicle ID")

    url = (f"{SM_API_URL}/vehicle/{vehicle}/costnote.json?date={date}&costtype={costtype}"
           f"&price={price}&currencyid={currency}&odometer={odometer}&note={quote(note)}"
           f"&repeatinterval={repeatinterval}"
           # Makes a retry of this request safe: an expense with the same clientid is stored only once
           f"&clientid={uuid.uuid4().hex}")
    # A stored expense answers {"id": <id of the new entry>}
    return connect_to_sm_rest(url)["id"]

def update_expense_entry(vehicle, costnote, **values):
    """
    Update an existing expense entry. Every value is optional - a value that is not passed keeps
    what is currently stored for this entry, so a single field can be changed on its own.

    Accepted values are the same as for add_expense_entry(): date, costtype, price, currencyid,
    odometer, note and repeatinterval.
    """

    if vehicle == 0:
        raise Exception("Invalid vehicle ID")

    parameters = "".join([f"&{name}={quote(str(value))}" for name, value in values.items()])
    url = f"{SM_API_URL}/vehicle/{vehicle}/costnote/{costnote}.json?{parameters}"
    return connect_to_sm_rest(url)

def delete_expense_entry(vehicle, costnote):
    """
    Delete an existing expense entry. This cannot be undone.
    """

    if vehicle == 0:
        raise Exception("Invalid vehicle ID")

    url = f"{SM_API_URL}/vehicle/{vehicle}/costnote/{costnote}.delete"
    return connect_to_sm_rest(url)

def main():
    vehicle_Id = 0  # set vehicle ID!

    date = datetime.date.today().strftime("%d.%m.%Y")
    costtype = 7
    price = 89.4
    currencyId = 0
    odometer = 123456
    note = "Sample entry created by the Spritmonitor API sample code"

    # add a one-off expense; the answer carries the id of the new entry
    costnote_Id = add_expense_entry(vehicle_Id, date, costtype, price, currencyId, odometer, note)
    print(f"Expense entry {costnote_Id} added")

    # turn it into an expense that repeats every 12 months and correct its price. All other
    # values of the entry stay as they are.
    update_expense_entry(vehicle_Id, costnote_Id, price=99.9, repeatinterval=12)
    print("Expense entry updated")

    # remove it again, so that running this sample leaves no data behind. Comment this out if you
    # want to keep the entry.
    delete_expense_entry(vehicle_Id, costnote_Id)
    print("Expense entry deleted")

if __name__ == "__main__":
    main()
