import requests
import os
import json
import uuid
import datetime

SM_API_URL = "https://api.spritmonitor.de/v1"

# To set your enviornment variables in your terminal run the following line:
# export 'BEARER_TOKEN'='<your_bearer_token>'
# export 'APP_TOKEN'='<your_app_token>'
bearer_token = os.environ.get("BEARER_TOKEN")
app_token = os.environ.get("APP_TOKEN")

# The values of a reminder, as /reminders.json returns them and as adding or updating one takes them
REMINDER_FIELDS = ("nextdate", "days_before", "interval_months", "next_odometer", "odo_interval",
                   "mail_notification", "note")

def bearer_auth(r):
    """
    Set authorization header
    """

    r.headers["Authorization"] = f"Bearer {bearer_token}"
    r.headers["Application-ID"] = app_token
    r.headers["User-Agent"] = "Python Spritmonitor API Access Example"
    return r

def connect_to_sm_rest(url, params=None):
    """
    Send request to Spritmonitor REST endpoint
    """
    response = requests.request("GET", url, params=params, auth=bearer_auth, timeout=30)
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
    update or delete an entry report the outcome in the response body instead: "errors" is 0 when
    the request went through, otherwise it holds the number of problems and "errormessages"
    describes them. Looking at the status code alone would mistake a rejected entry for a stored
    one, so always check the body as well.
    """
    if isinstance(result, dict) and result.get("errors"):
        raise Exception(
            "Request was rejected: {}".format(json.dumps(result.get("errormessages", {})))
        )
    return result

def list_reminders():
    """
    The reminders of all vehicles of the user, including one-off reminders already marked as done
    ("completed": 1).
    """
    return connect_to_sm_rest(f"{SM_API_URL}/reminders.json")

def add_reminder(vehicle, nextdate=None, days_before=None, interval_months=None, next_odometer=None,
                 odo_interval=None, mail_notification=0, note=None):
    """
    vehicle           Numeric Spritmonitor ID of the vehicle to add the reminder to
    nextdate          Due date in format DD.MM.YYYY, after today
    days_before       How many days before nextdate the reminder becomes due (1 to 14). Always send
                      it with nextdate: without it the reminder never becomes due by date
    interval_months   Repeat by date every so many months (1 to 24), None for a one-off reminder
    next_odometer     Odometer value at which the reminder is due, not below the vehicle's highest
                      odometer
    odo_interval      Repeat by odometer every so many distance units (200 to 200000)
    mail_notification 1 sends a mail when the reminder becomes due
    note              Free text note, e.g. "Oil change"

    Give nextdate, next_odometer or both. The answer does not contain the id of the new reminder:
    read it back from the list, see find_reminder().
    """

    if vehicle == 0:
        raise Exception("Invalid vehicle ID")

    params = {
        "nextdate": nextdate, "days_before": days_before, "interval_months": interval_months,
        "next_odometer": next_odometer, "odo_interval": odo_interval,
        "mail_notification": mail_notification, "note": note,
        # Makes a retry of this request safe: a reminder with the same clientid is stored only once
        "clientid": uuid.uuid4().hex,
    }
    return connect_to_sm_rest(f"{SM_API_URL}/vehicle/{vehicle}/reminder.json", params)

def update_reminder(reminder, **changes):
    """
    Update an existing reminder, as returned by list_reminders() or find_reminder().

    An update replaces the whole reminder: a value that is not sent is emptied. So this sends all
    current values of the reminder again, with the given changes applied, e.g.
    update_reminder(reminder, note="Oil change and filter").
    """
    params = {field: reminder.get(field) for field in REMINDER_FIELDS}
    params.update(changes)
    url = f"{SM_API_URL}/vehicle/{reminder['vehicle']}/reminder/{reminder['id']}.json"
    return connect_to_sm_rest(url, params)

def complete_reminder(reminder):
    """
    Mark a reminder as done. Only a reminder that is due right now is changed: a one-off reminder
    gets "completed": 1, a repeating one moves on to its next date and odometer. For a reminder
    that is not due yet nothing changes, and the answer still reports no error.
    """
    url = f"{SM_API_URL}/vehicle/{reminder['vehicle']}/reminder/{reminder['id']}.complete"
    return connect_to_sm_rest(url)

def delete_reminder(reminder):
    """
    Delete a reminder. This cannot be undone.
    """
    url = f"{SM_API_URL}/vehicle/{reminder['vehicle']}/reminder/{reminder['id']}.delete"
    return connect_to_sm_rest(url)

def find_reminder(vehicle, note):
    """
    Look up a reminder of the vehicle by its note, to get hold of the id that adding a reminder
    does not return. Returns None if there is no such reminder.
    """
    for reminder in list_reminders():
        if reminder["vehicle"] == vehicle and reminder["note"] == note:
            return reminder
    return None

def main():
    vehicle_Id = 0  # set vehicle ID!

    note = "Sample reminder created by the Spritmonitor API sample code"
    # Due in 5 days and reminded 7 days ahead, so it is due right away; repeats every 12 months
    nextdate = (datetime.date.today() + datetime.timedelta(days=5)).strftime("%d.%m.%Y")

    add_reminder(vehicle_Id, nextdate=nextdate, days_before=7, interval_months=12, note=note)
    print("Reminder added")

    # adding does not return the id, so read the reminder back to get it
    reminder = find_reminder(vehicle_Id, note)
    if reminder is None:
        raise Exception("The reminder that was just added could not be found")
    print(json.dumps(reminder, indent=4, sort_keys=True))

    # switch on the mail. All other values are sent again unchanged.
    update_reminder(reminder, mail_notification=1)
    print("Reminder updated")

    # it is due, so marking it as done moves it on by its interval of 12 months
    complete_reminder(reminder)
    reminder = find_reminder(vehicle_Id, note)
    print(f"Reminder done, next due on {reminder['nextdate']}")

    # remove it again, so that running this sample leaves no data behind. Comment this out if you
    # want to keep the reminder.
    delete_reminder(reminder)
    print("Reminder deleted")

if __name__ == "__main__":
    main()
